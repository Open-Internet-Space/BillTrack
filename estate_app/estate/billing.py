"""Calendar-day rent waivers; monetary results are authoritative on the server."""
import calendar
import datetime as dt
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.core.exceptions import ValidationError


def billing_commencement(construction_basis, order_date, retail_commenced_on=None, *, wait_days=15, cutoff_day=15):
    if construction_basis == 'allottee':
        return retail_commenced_on
    if construction_basis != 'institute' or not order_date:
        return None
    checkpoint = order_date + dt.timedelta(days=wait_days)
    if checkpoint.day <= cutoff_day:
        return checkpoint.replace(day=cutoff_day + 1)
    return (checkpoint.replace(day=1) + dt.timedelta(days=32)).replace(day=1)


def holiday_rent(full_month_rent, year, month, start=None, end=None, *, billable_from=None):
    try:
        amount = Decimal(str(full_month_rent))
        if not amount.is_finite() or not Decimal('0') <= amount <= Decimal('99999999.99'):
            raise InvalidOperation
        if amount != amount.quantize(Decimal('0.01')):
            raise InvalidOperation
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError({'full_month_rent': 'Enter a nonnegative amount with at most two decimal places.'})
    if not isinstance(year, int) or not isinstance(month, int) or not 2000 <= year <= 2100 or not 1 <= month <= 12:
        raise ValidationError('Choose a valid billing month and year (2000–2100).')
    if (start is None) != (end is None):
        raise ValidationError({'holiday_end_date': 'Enter both holiday dates or clear both.'})
    if start is not None and (type(start) is not dt.date or type(end) is not dt.date or end < start):
        raise ValidationError({'holiday_end_date': 'Holiday end must be on or after its start date.'})
    days = calendar.monthrange(year, month)[1]
    first, last = dt.date(year, month, 1), dt.date(year, month, days)
    charge_start = max(first, billable_from) if billable_from else first
    if charge_start > last:
        raise ValidationError({'month': f'Billing starts on {billable_from:%d %B %Y}.'})
    billable_days = (last - charge_start).days + 1
    closed = max(0, (min(end, last) - max(start, charge_start)).days + 1) if start else 0
    subtotal = (amount * billable_days / days).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    rent = (amount * (billable_days - closed) / days).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    result = {'days_in_month': days, 'closed_days': closed,
              'waiver_amount': subtotal - rent, 'applicable_rent': rent}
    if billable_from is not None:
        result['billable_days'] = billable_days
    return result


def annual_revisions(rate, as_of, through, *, flat=False, increase=500, month=4):
    rate = Decimal(str(rate))
    if not rate.is_finite() or rate <= 0 or rate != rate.quantize(Decimal('0.0001')):
        raise ValidationError({'rate': 'Enter a positive rate with at most four decimal places.'})
    if type(as_of) is not dt.date or type(through) is not dt.date:
        raise ValidationError('Record actual rate as-of and preview dates.')
    if not 2000 <= through.year <= 2100:
        raise ValidationError('Choose a preview date between 2000 and 2100.')
    if not increase:
        return []
    multiplier = 1 + Decimal(increase) / 10000
    revisions = []
    for year in range(max(2026, as_of.year), through.year + 1):
        day = dt.date(year, month, 1)
        if as_of < day <= through:
            rate = (rate * multiplier).quantize(Decimal('0.01' if flat else '0.0001'), rounding=ROUND_HALF_UP)
            revisions.append({'effective_date': day, 'rate': rate})
    return revisions


def rent_schedule(term, year, month):
    holiday_rent(0, year, month)
    through = dt.date(year, month, calendar.monthrange(year, month)[1])
    revision = term.original_award.rent_revisions.filter(effective_date__lte=through).order_by('-effective_date').first()
    if revision is None:
        raise ValidationError({'rent_revision': 'Record the accepted rate and its as-of date on the original award.'})
    flat = term.rent_basis == 'flat'
    proposed = annual_revisions(revision.rate, revision.effective_date, through, flat=flat, **term.notice_rent_rule) if term.notice_governed else []
    return {'revision_id': revision.pk, 'rate': revision.rate, 'area': term.actual_area,
            'approval_reference': revision.approval_reference,
            'full_month_rent': (revision.rate if flat else revision.rate * term.actual_area).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
            'missing_revision_dates': [item['effective_date'] for item in proposed],
            'proposed_rate': proposed[-1]['rate'] if proposed else revision.rate}


def notice_interest(principal, start, as_of, principal_payments, *, rate=1200, year_days=365):
    """Simple interest using dated principal receipts and the award's annual basis."""
    if start is None or as_of <= start:
        return Decimal('0.00')
    balance, interest, previous = Decimal(principal), Decimal('0'), start
    annual_rate = Decimal(rate) / 10000
    for day, amount in sorted(principal_payments, key=lambda item: item[0]):
        if day > as_of:
            break
        if day > previous:
            interest += balance * annual_rate * (day - previous).days / year_days
            previous = day
        balance = max(Decimal('0'), balance - amount)
    interest += balance * annual_rate * (as_of - previous).days / year_days
    return interest.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
