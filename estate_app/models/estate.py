"""Shop identity, contractual terms and physical possession are separate records."""
import calendar
import datetime as dt
import uuid
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models, router, transaction
from django.db.models.functions import Lower
from django.utils import timezone

from .settings import SystemSettings, TERM_RULE_DEFAULTS


def calendar_months(day, months):
    if day is None:
        return None
    index = day.year * 12 + day.month - 1 + months
    year, month = divmod(index, 12)
    return dt.date(year, month + 1, min(day.day, calendar.monthrange(year, month + 1)[1]))


def yearly_end(day):
    try:
        anniversary = day.replace(year=day.year + 1)
    except ValueError:  # A leap-day award remains valid through the next 28 February.
        anniversary = dt.date(day.year + 1, 3, 1)
    return anniversary - dt.timedelta(days=1)


class Shop(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    code = models.CharField(max_length=50, validators=[RegexValidator(
        r'\A[A-Z0-9][A-Z0-9._/-]*\Z', 'Use letters, digits, dots, slashes or hyphens for a shop code.')])
    name = models.CharField(max_length=200)
    location = models.CharField(max_length=250, blank=True)
    category = models.CharField(max_length=20, choices=[('day_food', 'Daytime food service'),
        ('utility', 'Utility or other service'), ('night_utility', 'Night-time utility service')])
    space_type = models.CharField(max_length=20, choices=[('space', 'Space'), ('room', 'Constructed room')], default='space')
    advertised_area = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True,
                                           validators=[MinValueValidator(Decimal('0.0001'))])
    authorized_services = models.TextField(blank=True)
    opens_at = models.TimeField(null=True, blank=True)
    closes_at = models.TimeField(null=True, blank=True)
    hours_exception_reference = models.CharField(max_length=250, blank=True)
    active = models.BooleanField(default=True)
    availability_confirmed_on = models.DateField(null=True, blank=True)
    availability_reference = models.CharField(max_length=250, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'premises'
        verbose_name_plural = 'premises'
        ordering = ['code']
        constraints = [models.UniqueConstraint(Lower('code'), name='estate_shop_code_unique')]

    def __str__(self):
        return f'{self.code} — {self.name}'

    def clean(self):
        if self.pk and type(self).objects.filter(pk=self.pk).exclude(code=self.code).exists():
            if self.allotments.filter(models.Q(bills__isnull=False) | models.Q(charges__isnull=False)
                                      | models.Q(security_movements__isnull=False)).exists():
                raise ValidationError({'code': 'A premises code with financial history is protected. Correct its descriptive fields instead.'})
        if bool(self.availability_confirmed_on) != bool(self.availability_reference.strip()):
            raise ValidationError({'availability_reference': 'Record both the availability date and its reference.'})
        if self.availability_confirmed_on and self.availability_confirmed_on > timezone.localdate():
            raise ValidationError({'availability_confirmed_on': 'Availability cannot be confirmed in the future.'})
        if bool(self.opens_at) != bool(self.closes_at):
            raise ValidationError({'closes_at': 'Record both opening and closing times.'})

    @property
    def occupancy_status(self):
        if self.pk:
            terms = list(self.allotments.select_related('renewal_of', 'renewal_of__renewal_of'))
            periods = Allotment.possession_periods(terms)
            if any(end is None for _, end in periods.values()):
                return 'occupied'
            if periods:
                return 'vacant'
        return 'vacant' if self.availability_confirmed_on else 'unknown'

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        self.full_clean()
        return super().save(*args, **kwargs)


class Allotment(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    shop = models.ForeignKey(Shop, on_delete=models.PROTECT, related_name='allotments', null=True, blank=True, verbose_name='Legacy inventory reference')
    tenant = models.ForeignKey('Tenant', on_delete=models.PROTECT, related_name='allotments', verbose_name='Allottee')
    source_notice = models.CharField(max_length=100, blank=True)
    award_reference = models.CharField(max_length=250)
    letter_issued_on = models.DateField()
    agreement_basis = models.CharField(max_length=8, default='order', choices=[
        ('order', 'Allotment or extension order'), ('mou', 'MoU or go-ahead'),
    ])
    estate_rule_snapshot = models.JSONField(default=dict, editable=False)
    tender_reference = models.CharField(max_length=250, blank=True, default='')
    tender_selection = models.CharField(max_length=2, blank=True, default='',
        choices=[('H1', 'H1'), ('L1', 'L1')])
    tender_finalised_on = models.DateField(null=True, blank=True)
    offer_reference = models.CharField(max_length=250, blank=True, default='')
    offer_issued_on = models.DateField(null=True, blank=True)
    offer_communicated_on = models.DateField(null=True, blank=True)
    construction_basis = models.CharField(max_length=10, blank=True, default='',
        choices=[('institute', 'Institute-built'), ('allottee', 'Allottee-built')])
    retail_commenced_on = models.DateField(null=True, blank=True)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    end_basis = models.CharField(max_length=16, default='fixed', choices=[
        ('fixed', 'Fixed end date'), ('open', 'No fixed end date'), ('work_completion', 'Until work completion'),
    ])
    rent_basis = models.CharField(max_length=10, choices=[('area', 'Area × accepted rate'), ('flat', 'Flat monthly charge')], default='area')
    actual_area = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True, validators=[MinValueValidator(Decimal('0.0001'))])
    measurement_reference = models.CharField(max_length=250, blank=True)
    approved_rate_reference = models.CharField(max_length=250, blank=True)
    exception_reference = models.CharField(max_length=250, blank=True)
    exception_reason = models.TextField(blank=True, max_length=2000)
    notes = models.TextField(blank=True)
    termination_date = models.DateField(null=True, blank=True)
    termination_reference = models.CharField(max_length=250, blank=True)
    renewal_of = models.OneToOneField('self', on_delete=models.PROTECT, related_name='renewal', null=True, blank=True)
    temporary_until = models.DateField('Temporary extension end date', null=True, blank=True)
    regularised_on = models.DateField('Meeting approval date', null=True, blank=True)
    carry_forward_deposit = models.BooleanField('Carry forward existing security deposit', default=False)
    performance_reference = models.CharField(max_length=250, blank=True)
    approval_reference = models.CharField(max_length=250, blank=True)
    possession_date = models.DateField(null=True, blank=True)
    possession_reference = models.CharField(max_length=250, blank=True)
    handover_date = models.DateField(null=True, blank=True)
    handover_reference = models.CharField(max_length=250, blank=True)
    vacation_deadline = models.DateField(null=True, blank=True)
    vacation_reference = models.CharField(max_length=250, blank=True)
    security_initial_rent = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    security_not_applicable = models.BooleanField(default=False)
    security_exemption_reference = models.CharField(max_length=250, blank=True)
    security_required_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    security_timing = models.CharField(max_length=6, blank=True, default='', choices=[
        ('before', 'Before allotment order'), ('after', 'After allotment order')])
    security_offer_date = models.DateField(null=True, blank=True)
    security_due_date = models.DateField(null=True, blank=True, editable=False)
    security_requirement_reference = models.CharField(max_length=250, blank=True)
    security_requirement_reason = models.TextField(blank=True)
    security_extended_due_date = models.DateField(null=True, blank=True)
    security_extension_reference = models.CharField(max_length=250, blank=True)
    refund_review_status = models.CharField(max_length=20, default='pending', choices=[
        ('pending', 'Pending review'), ('cleared', 'Clearance reviewed'), ('exception', 'Authorized exception')])
    refund_review_reference = models.CharField(max_length=250, blank=True)
    refund_review_reason = models.TextField(blank=True)
    security_last_operation_id = models.UUIDField(null=True, blank=True, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['shop__code', '-start_date', '-pk']
        constraints = [
            models.CheckConstraint(check=models.Q(end_date__gte=models.F('start_date')), name='estate_term_date_order'),
            models.CheckConstraint(condition=(
                models.Q(end_basis='fixed', end_date__isnull=False)
                | models.Q(end_basis__in=['open', 'work_completion'], end_date__isnull=True)
            ), name='estate_term_end_basis_date'),
            models.CheckConstraint(check=(models.Q(rent_basis='area', actual_area__isnull=False, actual_area__gt=0)
                                          | models.Q(rent_basis='flat', actual_area__isnull=True)),
                                   name='estate_term_rent_basis_area'),
            models.UniqueConstraint(fields=['shop', 'award_reference'], condition=models.Q(renewal_of__isnull=True),
                                    name='estate_original_award_reference'),
            models.UniqueConstraint(fields=['tenant', 'award_reference'],
                                    condition=models.Q(renewal_of__isnull=True, shop__isnull=True),
                                    name='estate_register_award_reference'),
        ]

    def estate_rule(self, name):
        return self.estate_rule_snapshot.get(name, TERM_RULE_DEFAULTS[name])

    @property
    def notice_rent_rule(self):
        root = self.original_award
        return {'increase': root.estate_rule('notice_annual_increase_basis_points'),
                'month': root.estate_rule('notice_annual_increase_month')}

    @property
    def notice_extension_fee(self):
        return Decimal(self.estate_rule('notice_extension_fee_paise')) / 100

    @property
    def offer_deposit_due_on(self):
        if self.security_not_applicable:
            return None
        communicated = self.offer_communicated_on or self.offer_issued_on
        return communicated + dt.timedelta(days=self.estate_rule('offer_deposit_days')) if communicated else None

    @property
    def billing_commences_on(self):
        from ..estate.billing import billing_commencement
        return billing_commencement(self.construction_basis, self.letter_issued_on, self.retail_commenced_on,
            wait_days=self.estate_rule('institute_wait_days'),
            cutoff_day=self.estate_rule('institute_billing_cutoff_day'))

    def validate_document_dates(self):
        rules = self.estate_rule_snapshot
        if not isinstance(rules, dict) or rules.keys() - TERM_RULE_DEFAULTS.keys():
            raise ValidationError({'estate_rule_snapshot': 'Invalid saved estate rules.'})
        for name, value in rules.items():
            if type(value) is not int:
                raise ValidationError({'estate_rule_snapshot': 'Saved estate rules must be whole numbers.'})
            field = SystemSettings._meta.get_field(name)
            field.clean(value, None)
        if self.offer_communicated_on and (not self.offer_issued_on or self.offer_communicated_on < self.offer_issued_on):
            raise ValidationError({'offer_communicated_on': 'Communication cannot precede the offer letter.'})
        if self.offer_issued_on and self.tender_finalised_on and self.offer_issued_on < self.tender_finalised_on:
            raise ValidationError({'offer_issued_on': 'The offer cannot precede tender finalisation.'})
        if self.letter_issued_on and any(day and day > self.letter_issued_on for day in
                (self.tender_finalised_on, self.offer_issued_on, self.offer_communicated_on)):
            raise ValidationError({'letter_issued_on': 'The final order cannot precede the tender or offer evidence.'})
        if self.retail_commenced_on:
            if self.construction_basis != 'allottee':
                raise ValidationError({'retail_commenced_on': 'Record this date for an allottee-built shop.'})
            if (self.start_date and self.retail_commenced_on < self.start_date) or (
                    self.effective_end and self.retail_commenced_on > self.effective_end) or self.retail_commenced_on > timezone.localdate():
                raise ValidationError({'retail_commenced_on': 'Record an actual opening date within the term.'})

    @property
    def register_label(self):
        return self.tenant.display_name

    @property
    def record_scope(self):
        return ('legacy inventory', self.shop_id) if self.shop_id else ('register', self.tenant_id)

    def __str__(self):
        end = self.effective_end or self.get_end_basis_display()
        return f'{self.register_label} ({self.start_date} to {end})'

    def _lineage(self):
        current, seen, chain = self, set(), []
        while current is not None:
            identity = current.pk if current.pk is not None else id(current)
            if identity in seen:
                raise ValidationError({'renewal_of': 'A renewal chain cannot contain a cycle.'})
            seen.add(identity)
            chain.append(current)
            current = current.renewal_of if current.renewal_of_id else None
        return chain

    @property
    def original_award(self):
        return self._lineage()[-1]

    @property
    def notice_governed(self):
        return self.original_award.source_notice in ('368/2025', '369/2025', 'NITJSR/PDD/368/2025', 'NITJSR/PDD/369/2025')

    @property
    def extension_number(self):
        return len(self._lineage()) - 1

    @property
    def awaiting_regularisation(self):
        return self.temporary_until is not None and self.regularised_on is None

    @property
    def accepts_mou_as_renewal_evidence(self):
        return self.agreement_basis == 'mou' and not self.notice_governed

    @property
    def renewal_approved(self):
        return bool(self.renewal_of_id and not self.awaiting_regularisation
                    and (self.approval_reference or self.accepts_mou_as_renewal_evidence))

    def validate_temporary_extension(self):
        if self.temporary_until is None:
            if self.regularised_on:
                raise ValidationError({'regularised_on': 'Only a temporary extension can be regularised.'})
            return
        if not self.renewal_of_id:
            raise ValidationError({'temporary_until': 'A temporary extension must follow an existing allotment term.'})
        if self.start_date and self.temporary_until < self.start_date:
            raise ValidationError({'temporary_until': 'The temporary end date cannot precede the start date.'})
        if self.awaiting_regularisation and (self.temporary_until != self.end_date or self.approval_reference.strip()):
            raise ValidationError({'temporary_until': 'Use the temporary end date and leave final approval blank until regularisation.'})
        if self.regularised_on and self.end_date and self.end_date < self.temporary_until:
            raise ValidationError({'end_date': 'The approved end date must include the authorised temporary period.'})
        if self.regularised_on and (self.regularised_on > timezone.localdate() or
                                    (self.letter_issued_on and self.regularised_on < self.letter_issued_on)):
            raise ValidationError({'regularised_on': 'Enter the meeting approval date between the temporary order date and today.'})

    @property
    def effective_end(self):
        if self.end_date and self.termination_date:
            return min(self.end_date, self.termination_date)
        return self.end_date or self.termination_date

    def covers_period(self, start, end):
        return self.start_date <= end and (self.effective_end is None or self.effective_end >= start)

    def overlaps_term(self, other):
        return ((other.effective_end is None or self.start_date <= other.effective_end)
                and (self.effective_end is None or other.start_date <= self.effective_end))

    @property
    def possession_origin(self):
        term = self
        for previous in self._lineage()[1:]:
            if term.possession_date or not (term.renewal_approved or term.awaiting_regularisation) or previous.handover_date:
                break
            if previous.effective_end is None or term.start_date - previous.effective_end != dt.timedelta(days=1):
                break
            term = previous
        return term if term.possession_date else None

    @staticmethod
    def possession_periods(terms):
        periods = {}
        for term in sorted(terms, key=lambda item: item.start_date):
            origin = term.possession_origin
            if origin is not None:
                periods[origin.pk] = (origin.possession_date, term.handover_date)
        return periods

    @property
    def vacation_due_date(self):
        return self.vacation_deadline or calendar_months(self.effective_end, self.estate_rule('vacation_window_months'))

    @property
    def performance_review_due_date(self):
        end = self.effective_end
        return calendar_months(end, -2) if self.end_basis == 'fixed' else end

    @property
    def security_held(self):
        root = self.original_award
        return sum((movement.amount if movement.kind == 'received' else -movement.amount
                    for movement in root.security_movements.all()), Decimal('0'))

    @property
    def security_effective_due_date(self):
        root = self.original_award
        return root.security_extended_due_date or root.security_due_date

    @property
    def security_refund_review_due(self):
        term = self.original_award
        while getattr(term, 'renewal', None):
            term = term.renewal
        return calendar_months(term.effective_end, term.estate_rule('security_refund_review_months'))

    def status_on(self, day):
        if day < self.start_date:
            return 'future'
        if self.effective_end is None or day <= self.effective_end:
            return 'current'
        if self.end_basis == 'work_completion' and self.termination_date:
            return 'completed'
        return 'terminated' if self.termination_date else 'expired'

    @property
    def status(self):
        return self.status_on(timezone.localdate())

    def validate_rent_basis(self):
        if self.rent_basis == 'flat':
            if self.actual_area is not None:
                raise ValidationError({'actual_area': 'Clear allotted area for a flat charge.'})
        elif self.actual_area is None:
            raise ValidationError({'actual_area': 'Record the allotted area.'})
        elif self.notice_governed and not self.measurement_reference.strip():
            raise ValidationError({'measurement_reference': 'Record the measurement reference for this notice-based allotment.'})

    def clean(self):
        self.validate_document_dates()
        self.validate_rent_basis()
        self.validate_temporary_extension()
        self.validate_security_applicability()
        self.validate_term_end()
        if not all([self.tenant_id, self.start_date, self.letter_issued_on]):
            return
        if self._state.adding and self.renewal_of_id and not self.shop_id:
            self.shop_id = self.renewal_of.shop_id
        shop = Shop.objects.filter(pk=self.shop_id).first() if self.shop_id else None
        if self.shop_id and shop is None:
            return  # Foreign-key field validation supplies the missing reference error.
        if self.start_date < self.letter_issued_on and not self.exception_reference.strip():
            raise ValidationError({'exception_reference': 'An earlier start requires the approved exception reference.'})
        if self.exception_reason.strip() and not self.exception_reference.strip():
            raise ValidationError({'exception_reference': 'Record the approval reference for the date exception reason.'})
        for field, reference in [('termination_date', 'termination_reference'), ('possession_date', 'possession_reference'),
                                 ('handover_date', 'handover_reference'), ('vacation_deadline', 'vacation_reference')]:
            if bool(getattr(self, field)) != bool(getattr(self, reference).strip()):
                raise ValidationError({reference: 'Record both the date and its evidence/reference.'})
        if self.possession_date and (self.possession_date > timezone.localdate()
                                    or not self.covers_period(self.possession_date, self.possession_date)):
            raise ValidationError({'possession_date': 'Initial possession must fall within the effective term and cannot be in the future.'})
        if self.handover_date:
            origin = self.possession_origin
            if origin is None or not max(self.start_date, origin.possession_date) <= self.handover_date <= timezone.localdate():
                raise ValidationError({'handover_date': 'Handover requires recorded or continued possession in this term and cannot be in the future.'})
        existing = type(self).objects.filter(pk=self.pk).first() if self.pk else None
        if self.regularised_on and not (existing and existing.temporary_until):
            raise ValidationError({'regularised_on': 'Save the temporary extension before recording its regularisation.'})
        if existing and ((bool(existing.temporary_until) != bool(self.temporary_until))
                         or (existing.regularised_on and not self.regularised_on)):
            raise ValidationError({'temporary_until': 'Keep the recorded temporary extension and its regularisation history.'})
        if self.carry_forward_deposit and not self.renewal_of_id:
            raise ValidationError({'carry_forward_deposit': 'Deposit carry-forward is available only on a renewal.'})
        if existing and existing.rent_basis != self.rent_basis and (
                existing.rent_revisions.exists() or existing.bills.exists()
                or existing.renewal_of_id or type(self).objects.filter(renewal_of_id=existing.pk).exists()):
            raise ValidationError({'rent_basis': 'The charge basis is fixed once a rate, bill or renewal is recorded.'})
        from ..estate.security import validate_security_requirement
        validate_security_requirement(self, existing)
        if existing and self.security_movements.exists() and (existing.shop_id, existing.tenant_id) != (self.shop_id, self.tenant_id):
            raise ValidationError('An award with security history cannot be moved to a different allotment register entry.')
        if existing and self.security_movements.exclude(kind='received').filter(effective_date__lt=self.letter_issued_on).exists():
            raise ValidationError('The original letter cannot follow an existing security debit.')
        if existing and existing.renewal_of_id != self.renewal_of_id:
            if existing.renewal_of_id or not getattr(self, '_link_existing_extension', False):
                raise ValidationError({'renewal_of': 'Use the reviewed action to link an existing extension. A recorded link cannot be changed here.'})
        descendants = []
        if existing:
            descendant = type(self).objects.filter(renewal_of_id=existing.pk).first()
            while descendant:
                descendants.append(descendant)
                descendant = type(self).objects.filter(renewal_of_id=descendant.pk).first()
        if existing and descendants and (existing.shop_id, existing.tenant_id) != (self.shop_id, self.tenant_id):
            raise ValidationError('An award with recorded extensions cannot be moved to a different allotment register entry.')
        if existing and not existing.renewal_of_id and self.source_notice != existing.source_notice:
            has_notice_bill = any(term.bills.filter(billing_policy='notices_368_369').exists()
                                  for term in [existing, *descendants])
            if descendants or has_notice_bill:
                raise ValidationError({'source_notice': 'The original notice is retained once extensions or notice invoices exist.'})
            if self.notice_governed:
                latest_rate = existing.rent_revisions.order_by('-effective_date').first()
                if latest_rate:
                    latest_rate.original_award = self
                    try:
                        latest_rate.clean()
                    except ValidationError as error:
                        raise ValidationError({'source_notice': 'Review the rent schedule against the notice. ' + ' '.join(error.messages)}) from error
        if existing and self.charges.exists() and (existing.shop_id,existing.tenant_id) != (self.shop_id,self.tenant_id):
            raise ValidationError('An allotment with assessed charges cannot be moved to a different allotment register entry.')
        if existing and self.bills.exists():
            if existing.shop_id != self.shop_id or existing.tenant_id != self.tenant_id:
                raise ValidationError('A billed allotment cannot be moved to a different allotment register entry.')
            for bill in self.bills.all():
                first = dt.date(bill.year, bill.month, 1)
                last = first.replace(day=calendar.monthrange(bill.year, bill.month)[1])
                if not self.covers_period(first, last):
                    raise ValidationError('The edited term would exclude an existing bill period.')
        if shop and not shop.active and (existing is None or existing.shop_id != self.shop_id) and (
                self.effective_end is None or self.effective_end >= timezone.localdate()):
            raise ValidationError({'shop': 'Retired premises cannot receive a current or future allotment.'})
        if self.renewal_of_id:
            chain = self._lineage()
            previous = chain[1]
            if previous.awaiting_regularisation:
                raise ValidationError({'renewal_of': 'Regularise the preceding temporary extension before recording a further renewal.'})
            if self.carry_forward_deposit and not (existing and existing.carry_forward_deposit) and chain[-1].security_held <= 0:
                raise ValidationError({'carry_forward_deposit': 'Record the actual deposit receipt under the original award before carrying forward a held balance.'})
            if self.rent_basis != previous.rent_basis:
                raise ValidationError({'rent_basis': 'A renewal retains the original charge basis.'})
            if len(chain) > 3:
                raise ValidationError({'renewal_of': 'Only two yearly extensions are permitted under the original award.'})
            if previous.shop_id != self.shop_id or previous.tenant_id != self.tenant_id:
                raise ValidationError({'renewal_of': 'A renewal must retain its allotment register entry.'})
            if previous.effective_end is None or self.start_date <= previous.effective_end:
                raise ValidationError({'start_date': 'A renewal must start after its preceding term ends.'})
            if self.regularised_on and not self.approval_reference.strip():
                raise ValidationError({'approval_reference': 'Record the meeting approval reference for regularisation.'})
            if not (self.awaiting_regularisation or self.accepts_mou_as_renewal_evidence) and (
                    not self.performance_reference.strip() or not self.approval_reference.strip()):
                raise ValidationError({'approval_reference': 'Renewal requires satisfactory performance and approval references.'})
            if not self.awaiting_regularisation and previous.notice_governed and (existing is None or existing.awaiting_regularisation or existing.renewal_of_id != self.renewal_of_id
                                             or existing.approval_reference != self.approval_reference):
                fee = previous.charges.filter(kind='extension_fee').first()
                if fee is None or fee.balance_due > 0:
                    raise ValidationError({'approval_reference': 'Assess and settle the notified extension fee before approving renewal.'})
            maximum = yearly_end(self.start_date)
            if self.end_date and self.end_date > maximum and not (self.exception_reference.strip() or self.accepts_mou_as_renewal_evidence):
                raise ValidationError({'end_date': 'A yearly extension cannot exceed one year without an approved exception.'})
        elif self.end_date and self.end_date > yearly_end(self.letter_issued_on) and not (
                self.exception_reference.strip() or self.accepts_mou_as_renewal_evidence):
            raise ValidationError({'end_date': 'An initial award exceeding one year requires an approved exception.'})
        peers = type(self).objects.exclude(pk=self.pk)
        peers = (peers.filter(shop_id=self.shop_id) if shop
                 else peers.filter(shop__isnull=True, tenant_id=self.tenant_id))
        if shop and self.possession_date and not (existing and existing.possession_date):
            initially_available = shop.availability_confirmed_on and shop.availability_confirmed_on <= self.possession_date
            handed_over = peers.filter(handover_date__lt=self.possession_date).exists()
            if not initially_available and not handed_over:
                raise ValidationError({'possession_date': 'Confirm initial availability or the previous handover before possession.'})
        for peer in peers:
            if self.overlaps_term(peer):
                raise ValidationError({'start_date': 'This register entry already has an overlapping allotment term.'})
        terms = [*peers, self]
        by_id = {term.pk: term for term in terms if term.pk}
        for term in terms:
            if term.renewal_of_id in by_id:
                term.renewal_of = by_id[term.renewal_of_id]
            if term.handover_date and term.possession_origin is None:
                raise ValidationError({'handover_date': 'Keep the possession evidence supporting the recorded handover.'})
        periods = sorted(self.possession_periods(terms).values(), key=lambda period: period[0])
        for (_, end), (start, _) in zip(periods, periods[1:]):
            if end is None or start <= end:
                raise ValidationError({'possession_date': 'Previous physical possession must end before a new possession begins.'})

    def validate_term_end(self):
        if self.end_basis == 'fixed' and self.end_date is None:
            raise ValidationError({'end_date': 'Enter the fixed end date or select a term without a fixed end date.'})
        if self.end_basis != 'fixed' and self.end_date is not None:
            raise ValidationError({'end_date': 'Clear the fixed end date for this term type.'})
        if self.end_basis != 'fixed' and (self.temporary_until or self.notice_governed):
            raise ValidationError({'end_basis': 'Temporary extensions and notice-governed terms need a fixed end date.'})
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({'end_date': 'End date must be on or after the start date.'})
        if self.termination_date and (
                (self.start_date and self.termination_date < self.start_date)
                or (self.end_date and self.termination_date > self.end_date)):
            raise ValidationError({'termination_date': 'The closure date must be within the contractual term.'})
        if self.end_basis == 'work_completion' and self.termination_date and self.termination_date > timezone.localdate():
            raise ValidationError({'termination_date': 'Record the actual work completion date on or before today.'})

    def validate_security_applicability(self):
        if self.security_not_applicable and (self.renewal_of_id or not self.security_exemption_reference.strip()):
            raise ValidationError({'security_exemption_reference': 'Record the MoU clause or authority for no deposit on the original allotment.'})
        if not self.security_not_applicable and self.security_exemption_reference.strip():
            raise ValidationError({'security_exemption_reference': 'Select Security deposit not applicable or clear its reference.'})

    def save(self, *args, **kwargs):
        using = kwargs.get('using') or router.db_for_write(type(self), instance=self)
        created = self._state.adding
        with transaction.atomic(using=using):
            # Reserve the SQLite writer before validating overlapping terms.
            if self.shop_id:
                Shop.objects.using(using).filter(pk=self.shop_id).update(active=models.F('active'))
            else:
                from .allottees import Tenant
                Tenant.objects.using(using).filter(pk=self.tenant_id).update(active=models.F('active'))
            if created and not self.estate_rule_snapshot:
                rules = SystemSettings.estate_rule_values(using=using)
                self.estate_rule_snapshot = {name: rules[name] for name in TERM_RULE_DEFAULTS}
            self.full_clean()
            result = super().save(*args, **kwargs)
            if created:
                self.seed_requirements()
            if self.renewal_of_id and not self.awaiting_regularisation:
                fee = self.renewal_of.charges.filter(kind='extension_fee').first()
                if fee and fee.renewal_term_id is None:
                    fee.renewal_term = self
                    fee.save(update_fields=['renewal_term','updated_at'])
            return result

    def seed_requirements(self):
        food_days = self.estate_rule('fssai_submission_days')
        for kind, due in [
            ('gst', self.letter_issued_on + dt.timedelta(days=self.estate_rule('gst_registration_days'))),
            ('food', self.letter_issued_on + dt.timedelta(days=food_days) if food_days else None),
            ('performance', self.performance_review_due_date),
        ]:
            self.requirements.get_or_create(kind=kind, defaults={'due_date': due})


def delete_empty_compliance_rows(collector, field, rows, using):
    removable = []
    protected = []
    for row in rows.select_related('allotment'):
        if (row.allotment.notice_governed or row.kind not in ('gst', 'food', 'performance')
                or not row.applicable or row.not_applicable_reason or row.submitted_on
                or row.verified_on or row.food_sales_start_on or row.unresolved_issue):
            protected.append(row)
        else:
            removable.append(row)
    if protected:
        models.PROTECT(collector, field, protected, using)
    models.CASCADE(collector, field, removable, using)


class AllotmentRequirement(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    allotment = models.ForeignKey(Allotment, on_delete=delete_empty_compliance_rows, related_name='requirements')
    kind = models.CharField(max_length=20, choices=[('police', 'Police verification (historical)'), ('gst', 'GSTIN evidence'),
        ('food', 'FSSAI licence or registration'), ('performance', 'Performance review'), ('other', 'Other condition')])
    condition_title = models.CharField('Requirement title', max_length=150, blank=True)
    applicable = models.BooleanField(default=True)
    not_applicable_reason = models.CharField(max_length=500, blank=True)
    due_date = models.DateField(null=True, blank=True)
    submitted_on = models.DateField(null=True, blank=True)
    submission_reference = models.CharField(max_length=250, blank=True)
    gst_evidence = models.CharField(max_length=20, blank=True, default='', choices=[
        ('certificate', 'GST registration certificate'), ('not_required', 'Documented non-registration basis'),
    ])
    food_sales_start_on = models.DateField('Planned or actual food sales start', null=True, blank=True)
    verified_on = models.DateField(null=True, blank=True)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    unresolved_issue = models.TextField('Compliance shortfall', blank=True,
        help_text='Describe the shortfall. Clear this field after the issue has been resolved.')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['due_date', 'pk']

    @property
    def requirement_label(self):
        return self.condition_title or self.get_kind_display()

    @property
    def action_due_date(self):
        if self.kind == 'performance':
            return self.allotment.performance_review_due_date
        if self.kind == 'food' and self.food_sales_start_on:
            return min(self.due_date, self.food_sales_start_on) if self.due_date else self.food_sales_start_on
        return self.due_date

    @property
    def status(self):
        if not self.applicable:
            return 'not_applicable'
        if self.unresolved_issue:
            return 'issue'
        if self.verified_on:
            return 'verified_late' if self.action_due_date and self.submitted_on and self.submitted_on > self.action_due_date else 'verified'
        if self.action_due_date and self.action_due_date < timezone.localdate():
            return 'overdue'
        return 'submitted' if self.submitted_on else 'pending'

    def validate_compliance_entry(self, evidence_changed=False):
        if self.kind == 'other' and self._state.adding and not self.condition_title.strip():
            raise ValidationError({'condition_title': 'Enter a title for this requirement.'})
        if self.kind != 'other' and self.condition_title:
            raise ValidationError({'condition_title': 'Use a title only for an additional condition.'})
        if self.kind in ('gst', 'performance') and not self.applicable:
            raise ValidationError({'applicable': 'This requirement must stay applicable.'})
        if evidence_changed and self.kind == 'gst' and self.submitted_on and not self.gst_evidence:
            raise ValidationError({'gst_evidence': 'Choose the registration certificate or documented non-registration basis.'})

    def clean(self):
        if self.gst_evidence and (self.kind != 'gst' or not self.submitted_on):
            raise ValidationError({'gst_evidence': 'Record this choice with a GST submission.'})
        if self.food_sales_start_on and (self.kind != 'food' or not self.applicable):
            raise ValidationError({'food_sales_start_on': 'Record this date only for an applicable food requirement.'})
        if not self.applicable and not self.not_applicable_reason.strip():
            raise ValidationError({'not_applicable_reason': 'Explain why this condition does not apply.'})
        if bool(self.submitted_on) != bool(self.submission_reference.strip()):
            raise ValidationError({'submission_reference': 'Record submission date and reference together.'})
        if bool(self.verified_on) != bool(self.verified_by_id):
            raise ValidationError({'verified_on': 'Verification requires a date and the verifying user.'})
        if self.verified_on and (not self.submitted_on or self.verified_on < self.submitted_on):
            raise ValidationError({'verified_on': 'Verify only after documented submission.'})
        if any(day and day > timezone.localdate() for day in (self.submitted_on, self.verified_on)):
            raise ValidationError('Submission and verification cannot be recorded in the future.')

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)
