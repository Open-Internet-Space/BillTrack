from django.core.exceptions import ValidationError as ModelValidationError
from django.db import IntegrityError, OperationalError, transaction
from django.db.models.deletion import ProtectedError
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from .context import operation, current_operation
from .deletion import deletion_plan, confirmed


CORRECTIONS_DISABLED = 'Corrections to saved records are turned off in System settings.'


def require_record_corrections():
    from ..models import SystemSettings
    if not SystemSettings.feature_enabled('record_corrections_enabled'):
        raise PermissionDenied(CORRECTIONS_DISABLED)


class AuditedViewSetMixin:
    correction_post_actions = ()

    def handle_exception(self, exc):
        if isinstance(exc, ModelValidationError):
            exc = ValidationError(exc.message_dict if hasattr(exc, 'message_dict') else exc.messages)
        elif isinstance(exc, ProtectedError):
            exc = ValidationError('This record has protected history. Retire or deactivate it instead.')
        elif isinstance(exc, IntegrityError):
            exc = ValidationError('These record or billing identifiers already exist or conflict. Refresh before retrying.')
        elif isinstance(exc, OperationalError) and 'locked' in str(exc).lower():
            return Response({'detail': 'Another change is in progress. Refresh records before retrying.'}, status=409)
        return super().handle_exception(exc)

    def dispatch(self, request, *args, **kwargs):
        with operation(source='api', reason='API create/read workflow'):
            if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
                with transaction.atomic():
                    response = super().dispatch(request, *args, **kwargs)
                    if response.status_code >= 400:
                        transaction.set_rollback(True)
                    return response
            return super().dispatch(request, *args, **kwargs)

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        context = current_operation.get()
        context.update(actor_id=request.user.pk, actor_name=request.user.get_username())
        if request.method in ('PUT', 'PATCH') or (
            request.method == 'POST' and self.action in self.correction_post_actions
        ):
            require_record_corrections()
        if request.method in ('PUT', 'PATCH', 'DELETE'):
            reason = request.headers.get('X-Change-Reason') or request.data.get('change_reason', '')
            if not isinstance(reason, str) or not reason.strip() or len(reason) > 2000:
                raise ValidationError({'change_reason': 'Enter a written reason (maximum 2000 characters).'})
            context['reason'] = reason.strip()
        if request.method == 'DELETE':
            plan = self.get_deletion_plan()
            token = request.headers.get('X-Deletion-Confirmation') or request.data.get('confirmation')
            if not confirmed(token, plan):
                raise ValidationError({'confirmation': 'Review deletion-preview and confirm the current affected records first.'})

    def get_deletion_plan(self):
        obj = self.get_object()
        soft = obj._meta.label_lower == 'estate_app.tenant' and (obj.bills.exists() or obj.allotments.exists())
        plan = deletion_plan([obj], soft=soft)
        if plan['protected']:
            raise ValidationError('This record has protected history. Retire or deactivate it instead.')
        return plan

    @action(detail=True, methods=['get'], url_path='deletion-preview')
    def deletion_preview(self, request, *args, **kwargs):
        plan = self.get_deletion_plan()
        return Response({'affected': plan['affected'], 'confirmation': plan['confirmation']})
