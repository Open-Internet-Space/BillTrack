"""Generate plain-text snapshots without touching dispatch or reminder state."""
import calendar
from decimal import Decimal
from django.core.exceptions import ValidationError as ModelValidationError
from string import Formatter
from .validation import PLACEHOLDER_DETAILS, validate_header
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from ..models import Tenant, SystemSettings
from ..views.bills import bill_read_queryset

def amount(value):
    return f'INR {value:.2f}'


def additional_values(allottee, config, bills, summaries, start, end, include_calculation):
    def display_date(value):
        return value.strftime('%d %b %Y') if value else ''

    terms = {bill.allotment_id for bill in bills}
    term = bills[0].allotment if len(terms) == 1 and None not in terms else None
    payments = sorted(
        ((payment, reference) for bill, reference, *_ in summaries for payment in bill.payments.all()),
        key=lambda item: (item[0].payment_date, item[0].pk),
    )
    receipts = [payment for payment, _ in payments if payment.source == 'receipt']

    values = {
        'allottee_type': allottee.type,
        'allottee_email': '' if allottee.email_not_provided else allottee.email,
        'allottee_contact': '' if allottee.contact_not_provided else allottee.contact,
        'allottee_gstin': '' if allottee.gstin_not_provided else allottee.gstin,
        'allottee_address': '' if allottee.address_not_provided else allottee.address,
        'organisation_department': config.letterhead_department if config else '',
        'organisation_address': config.letterhead_address if config else '',
        'supplier_gstin': config.supplier_gstin if config else '',
        'place_of_supply': config.place_of_supply if config else '',
        'bank_details': config.bank_details if config else '',
        'payment_remarks': config.invoice_remarks if config else '',
        'term_start_date': display_date(term.start_date) if term else '',
        'term_end_date': display_date(term.end_date) if term else '',
        'billing_start_date': display_date(term.billing_commences_on) if term else '',
        'billing_period': (start if start == end else f'{start} to {end}') if bills else '',
        'bill_count': str(len(bills)),
        'bill_references': ', '.join(reference for _, reference, *_ in summaries),
        'bill_due_dates': '\n'.join(f'{reference}: {due}' for _, reference, due, _, _ in summaries),
        'principal_due_total': amount(sum(principal for _, _, _, principal, _ in summaries)) if bills else '',
        'penalty_due_total': amount(sum(penalty for _, _, _, _, penalty in summaries)) if bills else '',
        'cash_received_total': amount(sum(p.amount + p.penalty_paid for p in receipts)) if bills else '',
        'security_applied_total': amount(sum(
            p.amount + p.penalty_paid for p, _ in payments if p.source == 'security_application'
        )) if bills else '',
        'latest_payment_date': display_date(receipts[-1].payment_date) if receipts else '',
        'payment_details': '\n'.join(
            f'{display_date(p.payment_date)} | {reference} | {p.get_source_display()}'
            + (f' {p.receipt_no}' if p.receipt_no and p.source == 'receipt' else '')
            + f' | Principal {amount(p.amount)} | Penalty {amount(p.penalty_paid)}'
            for p, reference in payments
        ) or ('No payments recorded for the selected bills.' if bills else ''),
        'penalty_calculation': '\n'.join(
            f'{reference}: {bill.penalty_calculation["formula"]} Remaining penalty: {amount(penalty)}.'
            for bill, reference, _, _, penalty in summaries
        ) if include_calculation else '',
    }
    for key, attribute in {
        'billed_total': 'total_amount', 'rent_total': 'rent', 'gst_total': 'gst_on_rent',
        'electricity_total': 'electric', 'water_total': 'water', 'holiday_waiver_total': 'holiday_waiver',
        'principal_paid_total': 'amount_paid', 'penalty_paid_total': '_penalty_paid_total',
    }.items():
        values[key] = amount(sum(getattr(bill, attribute) for bill in bills)) if bills else ''
    return values


def generate(allottee_id,bill_ids,template, *, include_insertions=False):
    bills=list(bill_read_queryset().filter(pk__in=bill_ids).order_by('year','month','pk'))
    if len(bills)!=len(bill_ids):
        raise ValidationError('A selected bill no longer exists. Refresh the bill selection.')
    if bills:
        tenant_id=bills[0].tenant_id
        if any(bill.tenant_id!=tenant_id for bill in bills) or (allottee_id and allottee_id!=tenant_id):
            raise ValidationError('Select bills belonging to one allottee only.')
        allottee=bills[0].tenant
    else:
        allottee=Tenant.objects.filter(pk=allottee_id).first()
        if not allottee:
            raise ValidationError('Choose an existing allottee.')
    config=SystemSettings.objects.first()
    lines=[]; total=Decimal('0'); summaries=[]
    for bill in bills:
        if bill.is_draft:
            raise ValidationError('Raise the selected notice invoice before preparing a dues email.')
        principal=bill.balance_due; penalty=bill.penalty
        total+=principal+penalty
        due=str(bill.due_date) if bill.deadline_established else 'Receipt not confirmed; due date not established'
        reference = bill.dispatch_ref_no or bill.invoice_no
        summaries.append((bill, reference, due, principal, penalty))
        lines.append(f'{bill.get_month_name()} {bill.year} | Reference: {reference}\n'
                     f'Due date: {due}\nRemaining principal: INR {principal:.2f}\n'
                     f'Remaining penalty: INR {penalty:.2f}\nOutstanding: INR {principal+penalty:.2f}')
    start = f'{calendar.month_name[bills[0].month]} {bills[0].year}' if bills else ''
    end = f'{calendar.month_name[bills[-1].month]} {bills[-1].year}' if bills else ''
    now=timezone.now()
    values={'allottee_name':allottee.name,'allotment_description':allottee.allotment_description,'organisation_name':config.letterhead_name if config else '',
            'signing_authority':config.signing_authority if config else '',
            'preparation_date':timezone.localtime(now).strftime('%d %b %Y'),
            'billing_start_month':start, 'billing_end_month':end,
            'bill_details':'\n\n'.join(lines) or 'No bills selected.', 'outstanding_total':f'INR {total:.2f}'}
    try:
        template.full_clean()
        sections = [(list(Formatter().parse(template.subject)), 240), (list(Formatter().parse(template.body)), 100000)]
        needed = {name for parts, _ in sections for _, name, _, _ in parts if name}
        if include_insertions or needed.difference(values):
            values.update(additional_values(allottee, config, bills, summaries, start, end,
                                            include_insertions or 'penalty_calculation' in needed))
        # Bound expanded text before allocating it, even with repeated bill_details placeholders.
        for parts, limit in sections:
            fields = {name for _, name, _, _ in parts}
            if fields & {'billing_start_month', 'billing_end_month'}:
                if not bills:
                    raise ValidationError('Select at least one bill to fill the billing period.')
                if 'allotment_description' in fields and not allottee.allotment_description.strip():
                    raise ValidationError('Enter the allotment description in the Allotments register before using this template.')
            length = sum(len(literal) + (len(values[name]) if name is not None else 0) for literal, name, _, _ in parts)
            if length > limit:
                raise ValidationError('The merged email is too long. Shorten the template or select fewer bills.')
        subject = template.subject.format_map(values)
        validate_header(subject)
    except ModelValidationError:
        raise ValidationError('Review the email template. Its subject must produce a single line and placeholders must be supported.')
    result = {'allottee_id':allottee.pk,'allottee_name':allottee.name,'template_id':template.pk,
            'bill_ids':[bill.pk for bill in bills], 'to':'' if allottee.email_not_provided else allottee.email,
            'cc':template.cc or (config.email_draft_cc if config else ''), 'bcc':config.email_draft_bcc if config else '', 'subject':subject,
            'body':template.body.format_map(values),'calculated_at':now.isoformat()}
    if include_insertions:
        result['insertions'] = [
            {'key': key, 'label': label, 'value': values[key], 'body_only': multiline or '\n' in values[key] or '\r' in values[key]}
            for key, label, _, multiline in PLACEHOLDER_DETAILS if values[key] and len(values[key]) <= 100000
        ]
    return result
