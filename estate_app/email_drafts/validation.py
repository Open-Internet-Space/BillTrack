"""Literal email placeholders and recipient validation; no template execution."""
from string import Formatter
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

PLACEHOLDER_DETAILS=(
    ('allottee_name', 'Allottee name', 'The selected person or business name.', False),
    ('allotment_description', 'Allotment description', 'The shop, premises or other identifier for this allotment; blank if not entered.', False),
    ('organisation_name', 'Organisation name', 'The organisation name configured in System Settings.', False),
    ('signing_authority', 'Signing authority', 'The signing authority configured in System Settings; may contain multiple lines.', True),
    ('preparation_date', 'Preparation date', 'The date this email is generated.', False),
    ('billing_start_month', 'First billing month', 'Earliest month and year among the selected bills.', False),
    ('billing_end_month', 'Last billing month', 'Latest month and year among the selected bills.', False),
    ('bill_details', 'Bill details', 'References, billing periods, receipt/due status and remaining amounts for selected bills.', True),
    ('outstanding_total', 'Outstanding total', 'The total outstanding for selected bills in INR.', False),
    ('allottee_type', 'Allottee type', 'The category in the Allotments register.', False),
    ('allottee_email', 'Allottee email', 'The recorded email address.', False),
    ('allottee_contact', 'Allottee contact number', 'The recorded telephone number.', False),
    ('allottee_gstin', 'Allottee GSTIN', 'The recorded GST registration number.', False),
    ('allottee_address', 'Allottee address', 'The recorded postal address.', True),
    ('organisation_department', 'Department', 'The department on the invoice letterhead.', False),
    ('organisation_address', 'Organisation address', 'The address on the invoice letterhead.', True),
    ('supplier_gstin', 'Supplier GSTIN', 'The GSTIN shown on invoices.', False),
    ('place_of_supply', 'Place of supply', 'The place of supply shown on invoices.', False),
    ('bank_details', 'Bank details', 'Payment instructions from the invoice settings.', True),
    ('payment_remarks', 'Payment remarks', 'The remarks from the invoice settings.', True),
    ('term_start_date', 'Allotment term start', 'Available when all selected bills link to the same term.', False),
    ('term_end_date', 'Allotment term end', 'Recorded end date when all selected bills link to the same term.', False),
    ('billing_start_date', 'Billing commencement date', 'Recorded billing commencement for the term linked to all selected bills.', False),
    ('billing_period', 'Billing period', 'Earliest through latest selected billing month.', False),
    ('bill_count', 'Number of bills', 'Number of selected bills.', False),
    ('bill_references', 'Bill references', 'References of the selected bills, separated by commas.', False),
    ('bill_due_dates', 'Bill due dates', 'Due date alongside each selected reference, when established.', True),
    ('billed_total', 'Amount billed', 'Sum of selected invoice charges including GST, in INR.', False),
    ('rent_total', 'Rent billed', 'Rent after any recorded waivers, before GST, in INR.', False),
    ('gst_total', 'GST billed', 'Total GST on rent for the selected bills, in INR.', False),
    ('electricity_total', 'Electricity billed', 'Total electricity charges for the selected bills, in INR.', False),
    ('water_total', 'Water billed', 'Total water charges for the selected bills, in INR.', False),
    ('holiday_waiver_total', 'Holiday rent waived', 'Total recorded holiday rent waivers for the selected bills, in INR.', False),
    ('principal_paid_total', 'Principal paid', 'Total credited to principal, including security applied to principal, in INR.', False),
    ('penalty_paid_total', 'Penalty paid', 'Recorded credits to penalty, including any security applied to penalty, in INR.', False),
    ('cash_received_total', 'Cash receipts total', 'Principal and penalty payments, excluding security applications, in INR.', False),
    ('security_applied_total', 'Security applied total', 'Security applied to principal or penalty on selected bills, in INR.', False),
    ('principal_due_total', 'Principal still due', 'Sum of remaining principal on the selected bills, in INR.', False),
    ('penalty_due_total', 'Penalty still due', 'Sum of remaining penalty or interest on the selected bills, in INR.', False),
    ('latest_payment_date', 'Latest receipt date', 'Most recent payment date on the selected bills, excluding security applications.', False),
    ('payment_details', 'Payment details', 'Receipt date, reference, principal and penalty components for selected bills.', True),
    ('penalty_calculation', 'Penalty calculation', 'BillTrack calculation and remaining penalty or interest for each selected bill.', True),
)
PLACEHOLDERS=tuple(item[0] for item in PLACEHOLDER_DETAILS)
HELP='Available placeholders: '+', '.join('{'+key+'}' for key in PLACEHOLDERS)

def validate_template(value):
    try:
        for _,name,spec,conversion in Formatter().parse(value):
            if name is not None and (name not in PLACEHOLDERS or spec or conversion):
                raise ValueError('Unsupported placeholder')
    except ValueError:
        raise ValidationError(HELP)

def validate_header(value):
    if '\r' in value or '\n' in value:
        raise ValidationError('Use a single line without newline characters.')

def validate_recipients(value):
    validate_header(value)
    if not value.strip():
        return
    for address in value.replace(';',',').split(','):
        if not address.strip():
            raise ValidationError('Enter email addresses separated by commas or semicolons.')
        validate_email(address.strip())
