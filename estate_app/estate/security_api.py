"""Security receipt history and signed superuser decisions; no bank transfers."""
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
import uuid

from django.core import signing
from django.db.models import F
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ..activity.api import AuditedViewSetMixin, require_record_corrections
from ..activity.context import operation
from ..models import Allotment, AllotmentRequirement, Bill, EstateCharge, EstateChargePayment, Payment, SecurityMovement, SystemSettings, Tenant
from .charges import charge_queryset
from .security import required_security


class SecurityMovementSerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(source='original_award.tenant.name',read_only=True)
    recorded_by_name = serializers.CharField(source='recorded_by.username',read_only=True)

    class Meta:
        model = SecurityMovement
        fields = '__all__'
        read_only_fields = ['uuid','kind','operation_id','applied_bill','applied_charge','recorded_by','created_at']

    def validate(self,attrs):
        if self.initial_data.get('kind','received') != 'received' or any(
                self.initial_data.get(key) for key in ('operation_id','applied_bill','applied_charge')):
            raise ValidationError('Use the reviewed security decision action for a debit or application.')
        return attrs

    def create(self,validated_data):
        return SecurityMovement.objects.create(**validated_data,kind='received',recorded_by=self.context['request'].user)


class SecurityReceiptAmountSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal('0.01'))
    expected_amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal('0.01'))


class SecurityEvidenceSerializer(serializers.Serializer):
    reference = serializers.CharField(max_length=250)
    transaction_id = serializers.CharField(max_length=250, allow_blank=True)
    reason = serializers.CharField(max_length=2000)
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal('0.01'))
    effective_date = serializers.DateField()


class SecurityMovementViewSet(AuditedViewSetMixin,mixins.CreateModelMixin,viewsets.ReadOnlyModelViewSet):
    queryset = SecurityMovement.objects.select_related('original_award__shop','original_award__tenant','recorded_by')
    serializer_class = SecurityMovementSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend,filters.SearchFilter,filters.OrderingFilter]
    filterset_fields = ['original_award','kind']
    search_fields = ['original_award__shop__code','original_award__tenant__name','reference']
    ordering_fields = ['effective_date','created_at']
    ordering = ['effective_date','pk']

    @action(detail=True, methods=['patch'], url_path='correct-amount')
    def correct_amount(self, request, pk=None):
        if not request.user.is_superuser:
            raise PermissionDenied('Only a superuser may correct security receipt amounts.')
        receipt = self.get_object()
        if receipt.kind != 'received':
            raise ValidationError('Only a deposit receipt amount can be corrected here.')
        values = SecurityReceiptAmountSerializer(data=request.data)
        values.is_valid(raise_exception=True)
        receipt._receipt_amount_correction = True
        receipt._expected_receipt_amount = values.validated_data['expected_amount']
        receipt.amount = values.validated_data['amount']
        receipt.save(update_fields=['amount'])
        return Response(self.get_serializer(receipt).data)

    def get_deletion_plan(self):
        raise ValidationError('Security movements are retained financial history.')

    @action(detail=True, methods=['patch'], url_path='correct-evidence')
    def correct_evidence(self, request, pk=None):
        if not request.user.is_superuser:
            raise PermissionDenied('Only a superuser may correct security movement evidence.')
        movement = self.get_object()
        Allotment.objects.filter(pk=movement.original_award_id).update(actual_area=F('actual_area'))
        movement.refresh_from_db()
        values = SecurityEvidenceSerializer(data=request.data, partial=True)
        values.is_valid(raise_exception=True)
        fields = values.validated_data
        if not fields:
            raise ValidationError('Enter at least one field to correct.')
        if movement.kind == 'applied' and fields.keys() & {'amount', 'effective_date'}:
            raise ValidationError('Amounts and dates for applied security require a linked ledger adjustment.')
        for field, value in fields.items():
            setattr(movement, field, value)
        movement._evidence_correction = True
        movement.save(update_fields=fields.keys())
        return Response(self.get_serializer(movement).data)


def security_requirement_suggestion(root):
    if root.security_not_applicable or root.security_required_amount is not None:
        return None
    rate = root.rent_revisions.filter(effective_date__lte=root.start_date).order_by('-effective_date').first()
    if rate is None or (root.rent_basis == 'area' and root.actual_area is None):
        return None
    rent = rate.rate if root.rent_basis == 'flat' else rate.rate * root.actual_area
    rent = rent.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    if rent <= 0:
        return None
    return {'initial_monthly_rent': f'{rent:.2f}', 'required_amount': f'{required_security(rent, root):.2f}'}


def security_summary(root):
    movements = list(root.security_movements.select_related('original_award__shop','original_award__tenant','recorded_by'))
    totals = {kind:sum((row.amount for row in movements if row.kind==kind),Decimal('0'))
              for kind in ('received','refunded','applied','forfeited')}
    held = totals['received']-totals['refunded']-totals['applied']-totals['forfeited']
    outstanding = (max(Decimal('0'), root.security_required_amount - totals['received'])
                   if root.security_required_amount is not None and not root.security_not_applicable else None)
    due = None if root.security_not_applicable else root.security_effective_due_date
    return {'id':root.pk,'uuid':str(root.uuid),'register_label':root.register_label,'tenant':root.tenant_id,
        'tenant_name':root.tenant.name,'award_reference':root.award_reference,
        'initial_monthly_rent':f'{root.security_initial_rent:.2f}' if root.security_initial_rent is not None else None,
        'required_amount':f'{root.security_required_amount:.2f}' if outstanding is not None else None,
        'not_applicable':root.security_not_applicable, 'exemption_reference':root.security_exemption_reference,
        'timing':root.security_timing, 'offer_date':root.security_offer_date.isoformat() if root.security_offer_date else None,
        'allotment_order_date':root.letter_issued_on.isoformat(),
        'post_order_deposit_days':root.estate_rule('post_order_deposit_days'),
        'security_rent_months':root.estate_rule('security_rent_months'),
        'security_rounding_rupees':root.estate_rule('security_rounding_rupees'),
        'due_date':root.security_due_date.isoformat() if root.security_due_date else None,
        'extended_due_date':root.security_extended_due_date.isoformat() if root.security_extended_due_date else None,
        'extension_reference':root.security_extension_reference,
        'requirement_reference':root.security_requirement_reference,'requirement_reason':root.security_requirement_reason,
        'effective_due_date':due.isoformat() if due else None,
        'outstanding_requirement':f'{outstanding:.2f}' if outstanding is not None else None,'deposit_overdue':bool(due and due<timezone.localdate() and outstanding),
        'held':f'{held:.2f}',**{key:f'{value:.2f}' for key,value in totals.items()},
        'refund_review_due':root.security_refund_review_due.isoformat() if root.security_refund_review_due else None,
        'refund_review_status':root.refund_review_status,
        'refund_review_reference':root.refund_review_reference,'refund_review_reason':root.refund_review_reason,
        'as_of':timezone.localdate().isoformat(),'movements':SecurityMovementSerializer(movements,many=True).data}


def refund_issues(root):
    from ..views.bills import bill_read_queryset
    issues = []
    latest = root
    while getattr(latest,'renewal',None):
        latest = latest.renewal
    if latest.effective_end is None or latest.effective_end >= timezone.localdate():
        issues.append('The final approved term has not ended.')
    if SystemSettings.feature_enabled('allotment_details_enabled') and not latest.handover_date:
        issues.append('Physical handover of the final term is not confirmed.')
    for award in Allotment.objects.filter(tenant_id=root.tenant_id,renewal_of__isnull=True,
                                           security_required_amount__isnull=False,security_not_applicable=False):
        if Decimal(security_summary(award)['outstanding_requirement'])>0:
            issues.append(f'Award {award.pk}: the reviewed security requirement is not fully received.')
    for bill in bill_read_queryset().filter(tenant_id=root.tenant_id):
        if bill.is_draft or bill.balance_due+bill.penalty>0:
            issues.append(f'Invoice {bill.invoice_no or bill.pk} is draft or has unresolved dues.')
    for charge in charge_queryset().filter(allotment__tenant_id=root.tenant_id):
        if charge.balance_due>0:
            issues.append(f'Charge {charge.pk} ({charge.allotment.register_label}) has unresolved dues.')
    for item in AllotmentRequirement.objects.exclude(kind='police').filter(allotment__tenant_id=root.tenant_id,applicable=True,verified_on__isnull=True):
        issues.append(f'Term {item.allotment_id}: {item.get_kind_display()} remains unverified.')
    for item in AllotmentRequirement.objects.exclude(kind='police').filter(allotment__tenant_id=root.tenant_id,applicable=True,
                                                   verified_on__isnull=False).exclude(unresolved_issue=''):
        issues.append(f'Term {item.allotment_id}: {item.unresolved_issue}')
    return issues


def security_fingerprint(root):
    terms = Allotment.objects.filter(tenant_id=root.tenant_id)
    bills = Bill.objects.filter(tenant_id=root.tenant_id)
    charges = EstateCharge.objects.filter(allotment__tenant_id=root.tenant_id)
    state = {'root':str(root.uuid),'as_of':timezone.localdate().isoformat(),
        'terms':list(terms.order_by('pk').values()),
        'requirements':list(AllotmentRequirement.objects.filter(allotment__in=terms).order_by('pk').values()),
        'bills':list(bills.order_by('pk').values()),
        'payments':list(Payment.objects.filter(bill__in=bills).order_by('pk').values()),
        'charges':list(charges.order_by('pk').values()),
        'charge_payments':list(EstateChargePayment.objects.filter(charge__in=charges).order_by('pk').values()),
        'movements':list(root.security_movements.order_by('pk').values()),
        'tenant_policy':list(Tenant.objects.filter(pk=root.tenant_id).values('uuid','due_days','penalty_type',
            'custom_penalty_rate','custom_penalty_lumpsum','custom_penalty_frequency')),
        'settings':list(SystemSettings.objects.order_by('pk').values())}
    return hashlib.sha256(json.dumps(state,sort_keys=True,default=str,separators=(',',':')).encode()).hexdigest()


class SecurityDecisionInput(serializers.Serializer):
    action = serializers.ChoiceField(choices=['requirement','apply_bill','apply_charge','refund','forfeit'])
    reference = serializers.CharField(max_length=250)
    reason = serializers.CharField(max_length=2000)
    initial_monthly_rent = serializers.DecimalField(max_digits=10,decimal_places=2,min_value=Decimal('0.01'),required=False)
    required_amount = serializers.DecimalField(max_digits=10,decimal_places=2,min_value=Decimal('0.01'),required=False)
    timing = serializers.ChoiceField(choices=['before','after'],required=False)
    offer_date = serializers.DateField(required=False,allow_null=True)
    pre_order_due_date = serializers.DateField(required=False,allow_null=True)
    extended_due_date = serializers.DateField(required=False,allow_null=True)
    extension_reference = serializers.CharField(max_length=250,required=False,allow_blank=True)
    amount = serializers.DecimalField(max_digits=10,decimal_places=2,min_value=Decimal('0.01'),required=False)
    interest_amount = serializers.DecimalField(max_digits=10,decimal_places=2,min_value=Decimal('0'),default=Decimal('0'))
    effective_date = serializers.DateField(required=False)
    bill = serializers.IntegerField(min_value=1,required=False)
    charge = serializers.IntegerField(min_value=1,required=False)
    exception_reference = serializers.CharField(max_length=250,required=False,allow_blank=True)

    def validate(self,attrs):
        required = ['initial_monthly_rent'] if attrs['action']=='requirement' else ['amount','effective_date']
        required += {'apply_bill':['bill'],'apply_charge':['charge']}.get(attrs['action'],[])
        for key in required:
            if key not in attrs:
                raise ValidationError({key:'Enter the actual reviewed value.'})
        if attrs['action']!='apply_bill' and attrs['interest_amount']:
            raise ValidationError('Only a bill application can include an explicit interest component.')
        return attrs


class SecurityConfirmationInput(serializers.Serializer):
    confirmation = serializers.CharField(max_length=8192)


def prepare_security_decision(root,data,actor,operation_id):
    root._security_actor,root._security_reason = actor,data['reason']
    before = security_summary(root)
    movement = receipt = None
    issues = []
    if data['action']=='requirement':
        if root.security_not_applicable:
            raise ValidationError('This security deposit is marked not applicable on the original allotment.')
        timing = data.get('timing', root.security_timing)
        if timing != root.security_timing:
            root.security_due_date = None
        root.security_timing = timing
        if timing == 'before':
            root.security_offer_date = data.get('offer_date', root.security_offer_date)
            root.security_due_date = data.get('pre_order_due_date', root.security_due_date)
        else:
            if data.get('offer_date') or data.get('pre_order_due_date'):
                raise ValidationError('Offer dates and offer deadlines apply only to pre-order deposits.')
            root.security_offer_date = None
        root.security_initial_rent = data['initial_monthly_rent']
        root.security_required_amount = data.get('required_amount',required_security(data['initial_monthly_rent'], root))
        root.security_requirement_reference,root.security_requirement_reason = data['reference'],data['reason']
        root.security_extended_due_date = data.get('extended_due_date')
        root.security_extension_reference = data.get('extension_reference','')
        root.refund_review_status,root.refund_review_reference,root.refund_review_reason = 'pending','',''
        root.security_last_operation_id = operation_id
        root.full_clean()
    else:
        movement = SecurityMovement(original_award=root,kind={'refund':'refunded','forfeit':'forfeited'}.get(data['action'],'applied'),
            amount=data['amount'],effective_date=data['effective_date'],reference=data['reference'],reason=data['reason'],
            recorded_by=actor,operation_id=operation_id)
        movement._security_authorized = True
        if data['action']=='refund':
            if root.security_required_amount is None and not root.security_not_applicable:
                raise ValidationError('Record the reviewed security requirement before refund clearance.')
            issues = refund_issues(root)
            exception = data.get('exception_reference','')
            if issues and not exception:
                raise ValidationError({'clearance':issues,'exception_reference':'An explicit authorized exception is required to refund with unresolved matters.'})
            root.refund_review_status = 'exception' if exception else 'cleared'
            root.refund_review_reference = exception or data['reference']
            root.refund_review_reason = data['reason']
            root.full_clean()
            if exception:
                movement.reason += '\nAuthorized exception: '+exception
        elif data['action']=='apply_bill':
            from ..views.bills import bill_read_queryset
            bill = get_object_or_404(bill_read_queryset(),pk=data['bill'])
            interest = data['interest_amount']
            principal = data['amount']-interest
            if principal<0 or principal>bill.balance_due or interest>bill.penalty:
                raise ValidationError('Review principal and interest separately; neither component may exceed the current balance.')
            movement.applied_bill = bill
            receipt = Payment(bill=bill,amount=principal,penalty_paid=interest,payment_date=data['effective_date'],
                source='security_application',operation_id=operation_id,recorded_by=actor,
                receipt_no=f'Security {operation_id}',notes=data['reference']+'\n'+data['reason'])
        elif data['action']=='apply_charge':
            charge = get_object_or_404(charge_queryset(),pk=data['charge'])
            movement.applied_charge = charge
            receipt = EstateChargePayment(charge=charge,amount=data['amount'],payment_date=data['effective_date'],
                source='security_application',operation_id=operation_id,recorded_by=actor,
                receipt_reference=data['reference'],notes=data['reason'])
        movement.full_clean()
        if receipt:
            receipt._security_authorized = True
            receipt._security_movement = movement
            receipt.full_clean()
    after = security_summary(root)
    if movement:
        after['held'] = f"{Decimal(before['held'])-movement.amount:.2f}"
        after[movement.kind] = f"{Decimal(before[movement.kind])+movement.amount:.2f}"
    settlement = None
    if receipt:
        target = receipt.bill if isinstance(receipt,Payment) else receipt.charge
        interest = receipt.penalty_paid if isinstance(receipt,Payment) else Decimal('0')
        settlement = {'target':target.pk,'register_label':target.allotment.register_label,
            'label':target.invoice_no if isinstance(receipt,Payment) else target.authority_reference,
            'principal_applied':f'{receipt.amount:.2f}','interest_applied':f'{interest:.2f}',
            'principal_remaining':f'{target.balance_due-receipt.amount:.2f}'}
    return {'before':before,'after':after,'clearance_issues':issues,'settlement':settlement},movement,receipt


class SecurityAccountSerializer(serializers.Serializer):
    def to_representation(self,instance):
        return security_summary(instance)


class SecurityAccountViewSet(AuditedViewSetMixin,viewsets.ReadOnlyModelViewSet):
    queryset = Allotment.objects.filter(renewal_of__isnull=True).select_related('shop','tenant')
    serializer_class = SecurityAccountSerializer
    permission_classes = [IsAuthenticated]

    def retrieve(self,request,*args,**kwargs):
        root = self.get_object()
        offer_due = root.offer_deposit_due_on
        recorded_offer = {
            'reference': root.offer_reference,
            'issued_on': root.offer_issued_on.isoformat() if root.offer_issued_on else None,
            'pre_order_due_date': offer_due.isoformat() if offer_due and offer_due <= root.letter_issued_on else None,
        }
        return Response({**security_summary(root), 'requirement_suggestion': security_requirement_suggestion(root),
                         'recorded_offer': recorded_offer, 'clearance_issues': refund_issues(root)})

    def get_deletion_plan(self):
        raise ValidationError('Security belongs to protected original award history.')

    @action(detail=True, methods=['patch'], url_path='correct-refund-exception')
    def correct_refund_exception(self, request, pk=None):
        if not request.user.is_superuser:
            raise PermissionDenied('Only a superuser may correct a refund exception.')
        Allotment.objects.filter(pk=pk).update(actual_area=F('actual_area'))
        root = self.get_object()
        if root.refund_review_status != 'exception':
            raise ValidationError('This award has no recorded refund exception.')
        values = SecurityEvidenceSerializer(data=request.data, partial=True)
        values.is_valid(raise_exception=True)
        fields = values.validated_data
        if fields.keys() != {'reference', 'reason'}:
            raise ValidationError('Enter the approval reference and reason for the refund exception.')
        root.refund_review_reference = fields['reference']
        root.refund_review_reason = fields['reason']
        root.save(update_fields=['refund_review_reference', 'refund_review_reason'])
        return Response(security_summary(root))

    @action(detail=True,methods=['post'],url_path='decision-preview')
    def decision_preview(self,request,pk=None):
        if not request.user.is_superuser:
            raise PermissionDenied('Only a superuser may review a security financial decision.')
        serializer = SecurityDecisionInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        root = self.get_object()
        fingerprint = security_fingerprint(root)
        operation_id = uuid.uuid4()
        result,_,_ = prepare_security_decision(root,serializer.validated_data,request.user,operation_id)
        payload = {'root':root.pk,'uuid':str(root.uuid),'actor':request.user.pk,'before':fingerprint,
            'operation':str(operation_id),'data':json.loads(json.dumps(serializer.validated_data,default=str))}
        return Response({**result,'confirmation':signing.dumps(payload,salt='estate-security-decision',compress=True),
                         'expires_in_seconds':600})

    @action(detail=True,methods=['post'],url_path='apply-decision')
    def apply_decision(self,request,pk=None):
        if not request.user.is_superuser:
            raise PermissionDenied('Only a superuser may confirm a security financial decision.')
        serializer = SecurityConfirmationInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            payload = signing.loads(serializer.validated_data['confirmation'],salt='estate-security-decision',max_age=600)
        except (signing.BadSignature,TypeError,ValueError):
            raise ValidationError('Preview the current security decision again.')
        if payload['actor']!=request.user.pk:
            raise PermissionDenied('This security preview belongs to another reviewer.')
        if str(payload['root'])!=str(pk):
            raise ValidationError('This preview belongs to another original award.')
        Allotment.objects.filter(pk=pk).update(actual_area=F('actual_area'))
        root = self.get_object()
        if str(root.uuid)!=payload['uuid']:
            raise ValidationError('The original award identity changed; preview again.')
        if str(root.security_last_operation_id)==payload['operation'] or root.security_movements.filter(operation_id=payload['operation']).exists():
            return Response({'account':security_summary(root),'already_applied':True})
        if security_fingerprint(root)!=payload['before']:
            raise ValidationError('Estate evidence or balances changed; preview the current decision again.')
        serializer = SecurityDecisionInput(data=payload['data'])
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if data['action'] == 'requirement':
            require_record_corrections()
        with operation(actor=request.user,source='api',reason=data['reason']):
            _,movement,receipt = prepare_security_decision(root,data,request.user,payload['operation'])
            if data['action'] in ('requirement','refund'):
                root.save()
            if movement:
                movement.save()
            if receipt:
                receipt.save()
        return Response({'account':security_summary(root),'already_applied':False})
