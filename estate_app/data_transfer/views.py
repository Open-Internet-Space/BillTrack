import json
import uuid
from pathlib import Path
from django import forms
from django.conf import settings
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import DatabaseError, transaction
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods
from .serialization import MAX_IMPORT_SIZE, MODELS
from .serialization import encode_export
from .packages import ESTATE_MODELS, MODES, PACKAGES, export_package, import_package, validate_package
from ..activity.admin import ReasonForm
from ..activity.context import operation
from ..activity.deletion import deletion_plan, confirmed
from django.db.models import F
from ..models import Tenant


class ImportForm(ReasonForm):
    file = forms.FileField(label='BillTrack data export (.json)', widget=forms.FileInput(attrs={'accept': '.json'}))
    mode = forms.ChoiceField(label='Import mode', choices=[
        ('merge', 'Merge into existing data'),
        ('apply', 'Apply application settings or update email templates'),
        ('replace', 'Replace data (complete backup or estate records)'),
    ], widget=forms.RadioSelect, initial='merge')
    confirm = forms.BooleanField(label='I reviewed the effects of Apply or Replace and confirm the change.',
                                 required=False)

    def clean_file(self):
        upload = self.cleaned_data['file']
        if upload.size > MAX_IMPORT_SIZE:
            raise ValidationError('Choose an export smaller than 25 MB.')
        try:
            data = json.load(upload)
            self.package, self.objects, self.logo = validate_package(data)
        except ValidationError as error:
            raise ValidationError(error.messages) from error
        except (ValueError, UnicodeError, RecursionError) as error:
            raise ValidationError('The file is not valid BillTrack JSON.') from error
        return upload

    def clean(self):
        cleaned = super().clean()
        mode = cleaned.get('mode')
        package = getattr(self, 'package', None)
        if mode and package and mode not in MODES[package]:
            self.add_error('mode', f'{PACKAGES[package][0]} supports: {", ".join(sorted(MODES[package]))}.')
        if mode in ('apply', 'replace') and not cleaned.get('confirm'):
            self.add_error('confirm', 'Confirm the effect before applying or replacing records.')
        return cleaned


def check_superuser(request):
    if not request.user.is_superuser:
        raise PermissionDenied


def replacement_plan(models=MODELS):
    return deletion_plan([obj for model in models for obj in model.objects.order_by('pk')])


@require_GET
def export_view(request):
    check_superuser(request)
    package = request.GET.get('package', 'full')
    if package not in PACKAGES:
        raise Http404
    with transaction.atomic():
        content = encode_export(export_package(package))
    response = HttpResponse(content, content_type='application/json')
    response['Content-Disposition'] = f'attachment; filename="billtrack-{package}-{timezone.now():%Y%m%dT%H%M%SZ}.json"'
    return response


@require_http_methods(['GET', 'POST'])
def transfer_view(request):
    check_superuser(request)
    form = ImportForm(request.POST or None, request.FILES or None)
    plan = replacement_plan()
    if request.method == 'POST' and form.is_valid():
        try:
            backup_id = uuid.uuid4()
            folder = Path(settings.BASE_DIR) / 'backups' / 'admin-imports'
            folder.mkdir(parents=True, exist_ok=True)
            with operation(actor=request.user, source='import', reason=form.cleaned_data['change_reason']), transaction.atomic():
                mode = form.cleaned_data['mode']
                package = form.package
                # Reserve the writer before comparing the confirmed plan or reading the backup.
                Tenant.objects.update(active=F('active'))
                estate_only = package == 'estate'
                plan_models = ESTATE_MODELS if estate_only else MODELS
                token_name = 'estate_confirmation' if estate_only else 'confirmation'
                if mode == 'replace' and not confirmed(request.POST.get(token_name), replacement_plan(plan_models)):
                    raise ValidationError('Review the current replacement effects, select the file again and confirm before replacing records.')
                # Keep the safety export private, and finish writing it before any deletion.
                with (folder / f'{backup_id}.json').open('xb') as stream:
                    stream.write(encode_export(export_package(package)))
                counts = import_package(package, form.objects, form.logo, mode, request.user)
            request.session['data_transfer_backup'] = str(backup_id)
            messages.success(request, f'Import completed. {PACKAGES[package][0]}: {counts["added"]} added, '
                             f'{counts.get("updated", 0)} updated, {counts["kept"]} kept.')
            return redirect('admin-data-transfer')
        except (ValidationError, DatabaseError, OSError) as error:
            message = (' '.join(error.messages) if isinstance(error, ValidationError)
                       else 'Import failed. Check for conflicting invoice numbers or unavailable backup/media storage. No data was changed.')
            form.add_error(None, message)
    backup_id = request.session.get('data_transfer_backup')
    return TemplateResponse(request, 'admin/data_transfer.html', {
        **admin.site.each_context(request), 'title': 'Export / import data and settings', 'form': form,
        'backup_url': reverse('admin-data-transfer-backup', args=[backup_id]) if backup_id else None,
        'replacement_plan': plan, 'estate_replacement_plan': replacement_plan(ESTATE_MODELS),
        'packages': PACKAGES,
    })


@require_GET
def backup_view(request, backup_id):
    check_superuser(request)
    target = Path(settings.BASE_DIR) / 'backups' / 'admin-imports' / f'{backup_id}.json'
    try:
        return FileResponse(target.open('rb'), as_attachment=True, filename=f'billtrack-before-import-{backup_id}.json')
    except FileNotFoundError as error:
        raise Http404 from error
