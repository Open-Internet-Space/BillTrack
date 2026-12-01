from decimal import Decimal

from ..activity.admin import CorrectionAdminMixin
from django.contrib import admin
from django import forms
from django.db import models
from django.utils.html import format_html
from ..models import SystemSettings
from ..admin_pagination import PaginationAdminMixin


class SystemSettingsForm(forms.ModelForm):
    notice_extension_fee = forms.DecimalField(
        label='Notice extension fee before tax (₹)', min_value=0, max_value=1000000,
        max_digits=9, decimal_places=2, help_text='Tax is reviewed on each assessment.')

    notice_interest_rate = forms.DecimalField(label='Notice simple interest rate (% per annum)',
        min_value=0, max_value=100, max_digits=5, decimal_places=2)
    notice_annual_increase = forms.DecimalField(label='Annual notice rent increase (%)',
        min_value=0, max_value=100, max_digits=5, decimal_places=2)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial.setdefault('notice_extension_fee', Decimal(self.instance.notice_extension_fee_paise) / 100)
        self.initial.setdefault('notice_interest_rate', Decimal(self.instance.notice_interest_basis_points) / 100)
        self.initial.setdefault('notice_annual_increase', Decimal(self.instance.notice_annual_increase_basis_points) / 100)


@admin.register(SystemSettings)
class SystemSettingsAdmin(CorrectionAdminMixin, PaginationAdminMixin, admin.ModelAdmin):
    form = SystemSettingsForm
    readonly_fields = ['logo_preview', 'updated_at', 'updated_by']
    formfield_overrides = {models.ImageField: {'widget': forms.FileInput}}
    fieldsets = [
        ('Estate features', {'fields': ['premises_enabled', 'allotment_details_enabled', 'record_corrections_enabled', 'new_signups_enabled', 'bill_email_enabled', 'bill_email_copy_enabled']}),
        ('Allotment and estate rules', {'fields': [
            'institute_wait_days', 'institute_billing_cutoff_day', 'offer_deposit_days',
            'post_order_deposit_days', 'security_refund_review_months',
            'security_rent_months', 'security_rounding_rupees', 'notice_extension_fee',
            'vacation_window_months', 'gst_registration_days', 'fssai_submission_days', 'expiry_alert_days'],
            'description': 'New terms capture these defaults when saved. The alert window applies to the current dashboard.'}),
        ('Billing deadlines and notice rules', {'fields': ['legacy_payment_days', 'notice_payment_days', 'notice_interest_rate', 'notice_interest_year_days',
            'notice_annual_increase', 'notice_annual_increase_month'],
            'description': 'New legacy bills capture the receipt deadline rule. Notice terms capture payment and interest rules when saved. Original awards set the annual revision rule for their rent schedule.'}),
        ('Letterhead', {'fields': ['letterhead_logo', 'logo_preview', 'letterhead_name',
                                  'letterhead_department', 'letterhead_address']}),
        ('Billed from', {'fields': ['billed_from', 'supplier_gstin', 'place_of_supply']}),
        ('Signing authority', {'fields': ['signing_authority']}),
        ('Invoice wording and reference', {'fields': ['reference_number_format', 'invoice_note', 'copy_to'],
                                          'description': 'Global wording applies whenever invoices are printed, including reprints of older bills. Use plain text and Enter for line breaks; HTML is not supported.'}),
        ('Payment information', {'fields': ['bank_details', 'invoice_remarks']}),
        ('Penalty calculation', {'fields': ['penalty_type', 'penalty_rate_pa', 'penalty_lumpsum', 'penalty_frequency']}),
        ('GST calculation', {'fields': ['gst_applicable', 'gst_rate', 'cgst_rate', 'sgst_rate']}),
        ('Manual email drafts', {'fields': ['email_draft_cc', 'email_draft_bcc']}),
        ('Last updated', {'fields': ['updated_at', 'updated_by']}),
    ]

    @admin.display(description='Current logo')
    def logo_preview(self, obj):
        from ..views.invoices import invoice_logo_data_uri
        return format_html('<img src="{}" alt="Current letterhead logo" style="max-width:180px;max-height:100px">',
                           invoice_logo_data_uri(obj))

    def has_add_permission(self, request):
        return not SystemSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

    def save_model(self, request, obj, form, change):
        obj.notice_extension_fee_paise = int(form.cleaned_data['notice_extension_fee'] * 100)
        obj.notice_interest_basis_points = int(form.cleaned_data['notice_interest_rate'] * 100)
        obj.notice_annual_increase_basis_points = int(form.cleaned_data['notice_annual_increase'] * 100)
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)
