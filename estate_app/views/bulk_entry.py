
"""Validate a batch against the same records and billing rules as single entry."""
import calendar
import hashlib
import json
from datetime import date

from django.core import signing
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from ..activity.context import current_operation
from ..models import Allotment, Bill, Tenant, SystemSettings
from ..serializers import BillSerializer, TenantSerializer
from .bulk_files import MAX_ROWS, download_template, read_batch


ALLOTMENT_COLUMNS = ('name', 'type', 'allotment_description', 'contact', 'email', 'gstin', 'address')
UTILITY_COLUMNS = ('allotment', 'electric', 'electric_reading', 'water', 'allottee_label')


class UtilityRow(serializers.Serializer):
    allotment = serializers.IntegerField(min_value=1, max_value=2**63 - 1)
    electric = serializers.DecimalField(min_value=0, max_digits=10, decimal_places=2)
    electric_reading = serializers.CharField(max_length=100, required=False, allow_blank=True)
    water = serializers.DecimalField(min_value=0, max_digits=10, decimal_places=2)


class BillingPeriod(serializers.Serializer):
    year = serializers.IntegerField(min_value=2000, max_value=2100)
    month = serializers.IntegerField(min_value=1, max_value=12)


def billing_period(data):
    period = BillingPeriod(data=data)
    period.is_valid(raise_exception=True)
    return period.validated_data


def normalized(row):
    return {key: value for key, value in row.items() if value not in (None, '')}


def allotment_batch(request, save):
    rows = read_batch(request, 'allotments', ALLOTMENT_COLUMNS)
    existing = Tenant.objects.values_list('name', 'allotment_description').iterator()
    seen = {(name.casefold(), desc.casefold()) for name, desc in existing}
    candidates, outcomes = [], []
    for number, raw in rows:
        serializer = TenantSerializer(data=normalized(raw), context={'request': request})
        outcome = {'row': number, 'label': str(raw.get('name', ''))}
        outcomes.append(outcome)
        if not serializer.is_valid():
            outcome['errors'] = serializer.errors
            continue
        values = serializer.validated_data
        key = (values['name'].casefold(), values.get('allotment_description', '').casefold())
        if key in seen:
            outcome['errors'] = {'name': 'An allotment with this name and description already exists.'}
            continue
        seen.add(key)
        candidates.append(serializer)
        outcome['label'] = ' — '.join(value for value in
                                     (values['name'], values.get('allotment_description')) if value)
    return finish_batch(request, candidates, outcomes, rows, save, 'Bulk create allotment profiles')


def available_terms(period):
    year, month = period['year'], period['month']
    first = date(year, month, 1)
    last = first.replace(day=calendar.monthrange(year, month)[1])
    return (Allotment.objects.filter(tenant__active=True, start_date__lte=last, end_date__gte=first)
            .exclude(termination_date__lt=first).select_related('tenant', 'shop')
            .order_by('tenant__name', 'tenant_id', 'pk'))


def term_label(term):
    return f'{term} · {term.award_reference}'


def utility_template(request):
    if not request.query_params.get('month') and not request.query_params.get('year'):
        return download_template('monthly_utilities', UTILITY_COLUMNS, request.query_params.get('format_type', 'xlsx'))
    period = billing_period(request.query_params)
    billed = Bill.objects.filter(**period).exclude(allotment=None).values_list('allotment_id', flat=True)
    terms = available_terms(period).exclude(pk__in=billed)
    rows = [
        {'allotment': term.pk, 'allottee_label': term_label(term)}
        for term in terms[:MAX_ROWS + 1]
    ]
    file_format = request.query_params.get('format_type')
    if file_format:
        # The blank template is also available when no period is supplied.
        return download_template('monthly_utilities', UTILITY_COLUMNS, file_format, rows[:MAX_ROWS])
    return Response({'terms': rows[:MAX_ROWS], 'truncated': len(rows) > MAX_ROWS})


def utility_batch(request, save):
    from .bills import preview_month

    period = billing_period(request.data)
    rows = read_batch(request, 'monthly_utilities', UTILITY_COLUMNS)
    rows = [(number, row) for number, row in rows if any(
        row.get(field) not in (None, '') for field in ('electric', 'electric_reading', 'water')
    ) or not row.get('allotment')]
    if not rows:
        raise ValidationError({'rows': 'Enter utility charges for at least one term.'})
    parsed = [(number, UtilityRow(data=normalized(raw))) for number, raw in rows]
    ids = {row.validated_data['allotment'] for _, row in parsed if row.is_valid()}
    terms = available_terms(period).filter(pk__in=ids)
    if save:
        terms = terms.select_for_update(of=('self',))
    terms = {term.pk: term for term in terms}
    bills = Bill.objects.filter(**period)
    existing = set(bills.filter(allotment_id__in=ids).values_list('allotment_id', flat=True))
    unlinked = set(bills.filter(allotment=None, billing_category='legacy', tenant_id__in={
        term.tenant_id for term in terms.values()
    }).values_list('tenant_id', flat=True))
    settings = SystemSettings.objects.first() or SystemSettings()
    candidates, outcomes, seen = [], [], set()
    for number, row in parsed:
        outcome = {'row': number}
        outcomes.append(outcome)
        if row.errors:
            outcome['errors'] = row.errors
            continue
        values = row.validated_data
        term_id = values['allotment']
        term = terms.get(term_id)
        if term is None:
            outcome['errors'] = {'allotment': 'Choose an active allottee and a term covering this month.'}
            continue
        outcome['label'] = term_label(term)
        if term_id in existing or term_id in seen:
            outcome['errors'] = {'allotment': 'This term already has a bill for the month or occurs twice in the batch.'}
            continue
        seen.add(term_id)
        if term.tenant_id in unlinked:
            outcome['errors'] = {'allotment': 'Review the unlinked historical bill for this allottee and month first.'}
            continue
        serializer = BillSerializer(data={**period, **values, 'tenant': term.tenant_id}, context={'request': request})
        if not serializer.is_valid():
            outcome['errors'] = serializer.errors
            if 'full_month_rent' in outcome['errors']:
                outcome['errors'] = {'rent_revision': 'Record a valid rent schedule for this term and month.'}
            continue
        bill = Bill(**serializer.validated_data)
        amounts = preview_month(bill, settings)
        outcome['rent'] = amounts['rent']
        outcome['warnings'] = amounts['rate_warnings']
        outcome['total'] = amounts['total_amount']
        candidates.append(serializer)
    return finish_batch(request, candidates, outcomes, [period, rows], save,
                        'Bulk create bills with monthly utility readings')


def finish_batch(request, candidates, outcomes, inputs, save, reason):
    valid = len(candidates) == len(outcomes)
    payload = json.dumps([request.user.pk, reason, inputs, outcomes], sort_keys=True)
    fingerprint = hashlib.sha256(payload.encode()).hexdigest()
    signer = signing.TimestampSigner(salt='billtrack.bulk-entry')
    if not save:
        return Response({'valid': valid, 'rows': outcomes, 'confirmation': signer.sign(fingerprint) if valid else None})
    try:
        reviewed = signer.unsign(str(request.data.get('confirmation', '')), max_age=1800)
    except signing.BadSignature:
        reviewed = None
    if not valid or reviewed != fingerprint:
        return Response({'detail': 'The batch changed or the preview expired. Preview the current batch again.'}, status=409)
    current_operation.get()['reason'] = reason
    for serializer in candidates:
        serializer.save()
    return Response({'created_count': len(candidates)}, status=201)
