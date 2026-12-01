import calendar
from datetime import date
from decimal import Decimal
from django.db.models import Q
from django.utils import timezone
from ...models import Allotment, Bill, SystemSettings
from .formatting import amount_to_words
from .formatting import format_money
from .branding import invoice_branding_context
from .formatting import round_rupees


def notice_note(bill):
    days = 'seven' if bill.payment_window_days == 7 else str(bill.payment_window_days)
    rule = bill.notice_interest_rule
    rate = Decimal(rule['rate']) / 100
    return (f'Payment is due within {days} calendar days after raising the invoice. '
            f"Late interest is {rate.normalize():f}% per annum simple interest on unpaid billed principal, "
            f"using actual days / {rule['year_days']}, only for days after the later of the deadline and confirmed email dispatch.")


def legacy_note(bill, system_settings):
    days = bill.payment_window_days
    if days == 5:
        return ''
    default_sentence = 'Due date is 5 day from date of issue of this invoice.'
    note = system_settings.invoice_note.removeprefix(default_sentence).strip()
    return f'Payment is due {days} calendar days after confirmed receipt. {note}'.strip()


def _invoice_carry_forward(bill, counted_ids):
    scope = Q(allotment_id=bill.allotment_id)
    if bill.allotment_id:
        scope |= Q(allotment__isnull=True, billing_category='legacy')
    earlier = list(Bill.objects.filter(
        scope, Q(year__lt=bill.year) | Q(year=bill.year, month__lt=bill.month),
        tenant_id=bill.tenant_id,
    ).exclude(pk__in=counted_ids).exclude(
        billing_policy='notices_368_369', raised_date__isnull=True,
    ).prefetch_related('payments'))

    coverage = []
    if bill.allotment_id and any(previous.allotment_id is None for previous in earlier):
        # An unlinked historical month can straddle renewals, but it must identify one award.
        award_id = bill.allotment.original_award.pk
        coverage = [
            (term.start_date, term.effective_end, term.original_award.pk)
            for term in Allotment.objects.filter(tenant_id=bill.tenant_id).select_related('renewal_of')
        ]

    balance = penalty = credit = Decimal('0')
    today = timezone.localdate()
    for previous in earlier:
        if bill.allotment_id and previous.allotment_id is None:
            first = date(previous.year, previous.month, 1)
            last = first.replace(day=calendar.monthrange(previous.year, previous.month)[1])
            matching_awards = {root for start, end, root in coverage if start <= last and (end is None or end >= first)}
            if matching_awards != {award_id}:
                continue
        counted_ids.add(previous.pk)
        if previous.status in ('Unpaid', 'Partial') and previous.deadline_established and previous.due_date < today:
            balance += previous.balance_due
            penalty += previous.penalty
        credit += max(Decimal('0'), previous.amount_paid - previous.total_amount)
    return balance, penalty, credit


def invoice_context(bill, system_settings=None):
    # Normalize all display-ready invoice values in one place to keep HTML/PDF
    # templates "dumb" and predictable.
    gst_rate = Decimal(bill.tenant.get_gst_rate() or 0)
    half_gst_rate = gst_rate / 2
    total_amount_before_gst = bill.rent + bill.electric + bill.water
    previous_balance, previous_penalty, previous_credit = _invoice_carry_forward(bill, {bill.pk})
    total_penalty = bill.penalty + previous_penalty
    excess_paid = max(Decimal('0'), bill.amount_paid - bill.total_amount) + previous_credit
    total_payable = max(Decimal('0'), bill.balance_due + previous_balance + total_penalty - excess_paid)
    invoice_date = bill.raised_date or bill.issue_date or bill.created_at.date()
    system_settings = system_settings if system_settings is not None else SystemSettings.get_settings()
    branding = invoice_branding_context(system_settings, bill.issue_date.year if bill.issue_date else bill.year)

    return {
        **branding,
        'bill': bill,
        'notice_policy': bill.billing_policy == 'notices_368_369',
        'policy_note': notice_note(bill) if bill.billing_policy == 'notices_368_369' else legacy_note(bill, system_settings),
        'full_month_rent': format_money(bill.full_month_rent) if bill.full_month_rent is not None else None,
        'holiday_waiver': format_money(bill.holiday_waiver),
        'invoice_no': bill.invoice_no or f"Pending-{bill.id}",
        'dispatch_ref_no': bill.dispatch_ref_no or branding['reference_placeholder'],
        'invoice_date': invoice_date.strftime('%d %B %Y'),
        'billing_period': f"{bill.get_month_name()} {bill.year}",
        'due_date': bill.due_date.strftime('%d %B %Y') if bill.due_date else 'Draft — not raised',
        'days_in_month': calendar.monthrange(bill.year, bill.month)[1],
        'gst_rate': f"{format_money(gst_rate).rstrip('0').rstrip('.')}%" if gst_rate else 'Nil',
        'cgst_rate': f"{format_money(half_gst_rate).rstrip('0').rstrip('.')}%" if half_gst_rate else 'Nil',
        'sgst_rate': f"{format_money(half_gst_rate).rstrip('0').rstrip('.')}%" if half_gst_rate else 'Nil',
        'igst_rate': f"{format_money(gst_rate).rstrip('0').rstrip('.')}%" if gst_rate else 'Nil',
        'is_igst': bill.gst_treatment == 'igst',
        'gst_treatment_label': 'IGST' if bill.gst_treatment == 'igst' else 'CGST + SGST',
        'rent': format_money(bill.rent),
        'electric': format_money(bill.electric),
        'electric_reading': bill.electric_reading or 'as recorded in bill',
        'water': format_money(bill.water),
        'gst_on_rent': format_money(bill.gst_on_rent),
        'cgst': format_money(bill.cgst_on_rent),
        'sgst': format_money(bill.sgst_on_rent),
        'igst': format_money(bill.igst_on_rent),
        'rent_with_gst': format_money(bill.rent_with_gst),
        'total_amount': format_money(bill.total_amount),
        'total_amount_before_gst': format_money(total_amount_before_gst),
        'previous_balance': format_money(previous_balance),
        'previous_penalty': format_money(previous_penalty),
        'penalty': format_money(total_penalty),
        'amount_paid': format_money(bill.amount_paid_including_penalty),
        'excess_paid': format_money(excess_paid),
        'balance_due': format_money(bill.balance_due),
        'total_payable': format_money(total_payable),
        'rounded_total_payable': f"{round_rupees(total_payable):,.0f}",
        'amount_in_words': amount_to_words(total_payable),
        'rounded_amount_in_words': amount_to_words(round_rupees(total_payable)),
    }


def consolidated_invoice_context(bills, system_settings=None):
    if not bills:
        return None

    groups = {(bill.tenant_id, bill.is_draft) for bill in bills}
    if len(groups) != 1:
        return None

    ordered = sorted(bills, key=lambda bill: (bill.year, bill.month, bill.pk))
    counted_ids = {bill.pk for bill in ordered}
    tenant = ordered[0].tenant

    rent = sum((bill.rent for bill in ordered), Decimal('0'))
    electric = sum((bill.electric for bill in ordered), Decimal('0'))
    water = sum((bill.water for bill in ordered), Decimal('0'))
    gst_on_rent = sum((bill.gst_on_rent for bill in ordered), Decimal('0'))
    cgst = sum((bill.cgst_on_rent for bill in ordered), Decimal('0'))
    sgst = sum((bill.sgst_on_rent for bill in ordered), Decimal('0'))
    igst = sum((bill.igst_on_rent for bill in ordered), Decimal('0'))
    total_amount = sum((bill.total_amount for bill in ordered), Decimal('0'))
    amount_paid = sum((bill.amount_paid_including_penalty for bill in ordered), Decimal('0'))

    last_bill = ordered[-1]
    system_settings = system_settings if system_settings is not None else SystemSettings.get_settings()
    branding = invoice_branding_context(system_settings, last_bill.issue_date.year if last_bill.issue_date else last_bill.year)
    by_term = {}
    for bill in ordered:
        by_term.setdefault(bill.allotment_id, []).append(bill)

    # Attribute an unselected historical bill to its latest eligible group only once.
    balance_due = excess_paid = credit_applied = previous_balance = penalty = total_payable = Decimal('0')
    latest_first = sorted(by_term.values(), key=lambda group: (group[-1].year, group[-1].month), reverse=True)
    for term_bills in latest_first:
        term_previous_balance, term_previous_penalty, previous_credit = _invoice_carry_forward(
            term_bills[-1], counted_ids,
        )
        term_balance = sum(bill.total_amount - bill.amount_paid for bill in term_bills)
        term_penalty = sum(bill.penalty for bill in term_bills) + term_previous_penalty
        balance_due += max(Decimal('0'), term_balance)
        term_due_before_credit = max(Decimal('0'), term_balance) + term_penalty + term_previous_balance
        term_credit = max(Decimal('0'), -term_balance) + previous_credit
        excess_paid += term_credit
        credit_applied += min(term_credit, term_due_before_credit)
        previous_balance += term_previous_balance
        penalty += term_penalty
        total_payable += max(Decimal('0'), term_due_before_credit - term_credit)

    first_period = f"{ordered[0].get_month_name()} {ordered[0].year}"
    last_period = f"{ordered[-1].get_month_name()} {ordered[-1].year}"
    billing_period = first_period if first_period == last_period else f"{first_period} - {last_period}"
    gst_rates = {Decimal(bill.tenant.get_gst_rate() or 0) for bill in ordered}
    gst_rate = gst_rates.pop() if len(gst_rates) == 1 else None
    half_gst_rate = gst_rate / 2 if gst_rate is not None else None
    treatments = {bill.gst_treatment for bill in ordered}
    due_dates = [bill.due_date for bill in ordered if bill.due_date]
    policies = {bill.billing_policy for bill in ordered}
    notice_policy = policies == {'notices_368_369'}
    billing_rules = {
        (bill.billing_policy, bill.payment_window_days,
         notice_note(bill) if bill.billing_policy == 'notices_368_369' else '')
        for bill in ordered
    }
    mixed_policies = len(billing_rules) > 1
    is_igst = treatments == {'igst'}
    gst_treatment_label = 'IGST' if is_igst else ('CGST + SGST' if treatments == {'cgst_sgst'} else 'Mixed')

    return {
        **branding,
        'tenant': tenant,
        'is_draft': all(bill.is_draft for bill in ordered),
        'notice_policy': notice_policy,
        'mixed_policies': mixed_policies,
        'policy_note': 'Use the payment deadlines shown for each month. Late interest applies under the terms of each bill.'
            if mixed_policies else notice_note(last_bill) if notice_policy else legacy_note(last_bill, system_settings),
        'bills': ordered,
        'invoice_no': f"Consolidated ({billing_period})",
        'dispatch_ref_no': branding['reference_placeholder'],
        'invoice_date': timezone.localdate().strftime('%d %B %Y'),
        'billing_period': billing_period,
        'due_date': max(due_dates).strftime('%d %B %Y') if due_dates else 'Draft — not raised',
        'gst_rate': f"{format_money(gst_rate).rstrip('0').rstrip('.')}%" if gst_rate else ('Mixed' if gst_rate is None else 'Nil'),
        'cgst_rate': f"{format_money(half_gst_rate).rstrip('0').rstrip('.')}%" if half_gst_rate else ('Mixed' if half_gst_rate is None else 'Nil'),
        'sgst_rate': f"{format_money(half_gst_rate).rstrip('0').rstrip('.')}%" if half_gst_rate else ('Mixed' if half_gst_rate is None else 'Nil'),
        'igst_rate': f"{format_money(gst_rate).rstrip('0').rstrip('.')}%" if gst_rate else ('Mixed' if gst_rate is None else 'Nil'),
        'is_igst': is_igst,
        'gst_treatment_label': gst_treatment_label,
        'rent': format_money(rent),
        'electric': format_money(electric),
        'water': format_money(water),
        'gst_on_rent': format_money(gst_on_rent),
        'cgst': format_money(cgst),
        'sgst': format_money(sgst),
        'igst': format_money(igst),
        'rent_with_gst': format_money(rent + gst_on_rent),
        'total_amount': format_money(total_amount),
        'total_amount_before_gst': format_money(rent + electric + water),
        'previous_balance': format_money(previous_balance),
        'penalty': format_money(penalty),
        'amount_paid': format_money(amount_paid),
        'excess_paid': format_money(excess_paid),
        'credit_applied': format_money(credit_applied),
        'balance_due': format_money(balance_due),
        'total_payable': format_money(total_payable),
        'rounded_total_payable': f"{round_rupees(total_payable):,.0f}",
        'amount_in_words': amount_to_words(total_payable),
        'rounded_amount_in_words': amount_to_words(round_rupees(total_payable)),
        'line_items': [
            {
                'index': index,
                'period': f"{bill.get_month_name()} {bill.year}",
                'invoice_no': bill.invoice_no or f"Pending-{bill.id}",
                'due_date': bill.due_date.strftime('%d %b %Y') if bill.due_date else 'Draft — not raised',
                'rent': format_money(bill.rent),
                'full_month_rent': format_money(bill.full_month_rent) if bill.full_month_rent is not None else None,
                'holiday_waiver': format_money(bill.holiday_waiver),
                'holiday_closed_days': bill.holiday_closed_days,
                'days_in_month': calendar.monthrange(bill.year, bill.month)[1],
                'holiday_start_date': bill.holiday_start_date,
                'holiday_end_date': bill.holiday_end_date,
                'rate_snapshot': f'{bill.rate_snapshot:.4f}' if bill.rate_snapshot is not None else None,
                'area_snapshot': f'{bill.area_snapshot:.4f}' if bill.area_snapshot is not None else None,
                'rent_revision_reference': bill.rent_revision_reference,
                'notes': bill.notes if bill.billing_category != 'other' else '',
                'electric_reading': bill.electric_reading,
                'electric': format_money(bill.electric),
                'water': format_money(bill.water),
                'gst_on_rent': format_money(bill.gst_on_rent),
                'total_amount': format_money(bill.total_amount),
            }
            for index, bill in enumerate(ordered, start=1)
        ],
    }
