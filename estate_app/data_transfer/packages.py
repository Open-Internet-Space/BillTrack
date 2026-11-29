"""Portable packages with deliberately limited, explicit import operations."""
from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from ..models import AccountAccess, EmailTemplate, Shop, SystemSettings
from .serialization import MODELS, export_data, validate_data
from .restoration import restore_data, restore_settings


PACKAGES = {
    'full': ('Complete business backup', 'Estate records, billing, payments and application settings'),
    'settings': ('Application settings', 'Billing rules, feature switches, invoice layout and logo'),
    'configuration': ('Email template configuration', 'Reusable bill, reminder and correspondence templates'),
    'users': ('Users', 'Usernames, names and email addresses for local account setup'),
    'premises': ('Shops and premises', 'Premises register, independent of contracts or bills'),
    'estate': ('Estate and billing records', 'Allottees, premises, contracts, bills, receipts, charges and security movements'),
}
ESTATE_MODELS = tuple(model for model in MODELS if model is not SystemSettings)
BUSINESS_MODELS = {'settings': (SystemSettings,), 'premises': (Shop,), 'estate': ESTATE_MODELS}
USER_FIELDS = ('username', 'first_name', 'last_name', 'email')
TEMPLATE_FIELDS = ('name', 'subject', 'body', 'active', 'cc', 'manual_only')


def export_package(package):
    if package == 'full':
        return export_data()
    if package in BUSINESS_MODELS:
        data = export_data(models=BUSINESS_MODELS[package])
    else:
        model, fields = (User, USER_FIELDS) if package == 'users' else (EmailTemplate, TEMPLATE_FIELDS)
        data = {'format': 'billtrack-data', 'records': list(model.objects.order_by(fields[0]).values(*fields)), 'logo': None}
    return {**data, 'version': 3, 'package': package, 'exported_at': timezone.now()}


class AccountDetailsForm(forms.ModelForm):
    class Meta:
        model = User
        fields = USER_FIELDS

    def validate_unique(self):
        # Already-present usernames are kept by the importer.
        pass


def validate_package(data):
    if not isinstance(data, dict) or data.get('version') != 3:
        objects, logo = validate_data(data)
        return 'full', objects, logo
    package = data.get('package')
    rows = data.get('records')
    if (type(data['version']) is not int or data.get('format') != 'billtrack-data'
            or not isinstance(package, str) or package not in PACKAGES or package == 'full'
            or not isinstance(rows, list) or 'logo' not in data):
        raise ValidationError('Choose a supported BillTrack package (.json).')
    if package in BUSINESS_MODELS:
        allowed = {model._meta.label_lower for model in BUSINESS_MODELS[package]}
        if any(not isinstance(row, dict) or not isinstance(row.get('model'), str) or row['model'] not in allowed for row in rows):
            raise ValidationError('The file contains records outside its declared package.')
        if package == 'settings' and len(rows) != 1:
            raise ValidationError('The settings package must contain exactly one settings record.')
        objects, logo = validate_data({**data, 'version': 2})
        return package, objects, logo

    if data['logo'] is not None:
        raise ValidationError('Only application settings may contain a letterhead logo.')
    fields = USER_FIELDS if package == 'users' else TEMPLATE_FIELDS
    validated = []
    names = set()
    for row in rows:
        if not isinstance(row, dict) or row.keys() != set(fields):
            raise ValidationError('Invalid fields in the selected package.')
        for field, value in row.items():
            expected = bool if field in ('active', 'manual_only') else str
            if type(value) is not expected:
                raise ValidationError(f'Invalid value for {field}.')
        if package == 'users':
            form = AccountDetailsForm(data=row)
            if not form.is_valid():
                raise ValidationError('Invalid user details: ' + ' '.join(
                    str(error) for errors in form.errors.values() for error in errors))
            record = form.cleaned_data
        else:
            template = EmailTemplate(**row)
            template.full_clean(validate_unique=False)
            record = row
        identity = record[fields[0]].casefold()
        if identity in names:
            raise ValidationError('The package contains duplicate names.')
        names.add(identity)
        validated.append(record)
    return package, validated, None


MODES = {
    'full': {'merge', 'replace'},
    'settings': {'apply'},
    'configuration': {'merge', 'apply'},
    'users': {'merge'},
    'premises': {'merge'},
    'estate': {'merge', 'replace'},
}


@transaction.atomic
def import_package(package, objects, logo, mode, actor):
    if mode not in MODES[package]:
        raise ValidationError('Choose a mode supported by this package.')
    if package in ('full', 'estate', 'premises'):
        replace_models = ESTATE_MODELS if package == 'estate' else MODELS
        return restore_data(objects, logo, mode, replace_models=replace_models)
    if package == 'settings':
        return restore_settings(objects[0].object, logo, actor)

    counts = {'added': 0, 'kept': 0, 'updated': 0}
    if package == 'configuration':
        existing = {item.name.casefold(): item for item in EmailTemplate.objects.order_by('name')}
        for record in objects:
            template = existing.get(record['name'].casefold())
            if template is None:
                EmailTemplate.objects.create(**record)
                counts['added'] += 1
            elif mode == 'apply':
                values = {key: value for key, value in record.items() if key != 'name'}
                EmailTemplate.objects.filter(pk=template.pk).update(**values)
                counts['updated'] += 1
            else:
                counts['kept'] += 1
        return counts

    local_names = {name.casefold() for name in User.objects.values_list('username', flat=True)}
    local_emails = {email.casefold() for email in User.objects.exclude(email='').values_list('email', flat=True)}
    local_emails.update(email.casefold() for email in AccountAccess.objects.exclude(verified_email__isnull=True)
                        .values_list('verified_email', flat=True) if email)
    local_emails.update(email.casefold() for email in AccountAccess.objects.exclude(signup_email__isnull=True)
                        .values_list('signup_email', flat=True) if email)
    for record in objects:
        if record['username'].casefold() in local_names:
            counts['kept'] += 1
            continue
        email = record['email'].casefold()
        if email and email in local_emails:
            raise ValidationError('An imported email address belongs to a different account. Review the package before importing.')
        user = User.objects.create_user(**record, is_active=False)
        AccountAccess.objects.update_or_create(user=user, defaults={'status': 'pending'})
        if email:
            local_emails.add(email)
        counts['added'] += 1
    return counts
