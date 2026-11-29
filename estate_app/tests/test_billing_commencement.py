from datetime import date
from unittest.mock import patch
from decimal import Decimal

from django.test import SimpleTestCase

from estate_app.estate.billing import billing_commencement, holiday_rent


class BillingCommencementTests(SimpleTestCase):
    def test_institute_order_wait_and_boundary(self):
        cases = (
            (date(2026, 5, 24), date(2026, 6, 16)),
            (date(2026, 5, 31), date(2026, 6, 16)),
            (date(2026, 6, 1), date(2026, 7, 1)),
            (date(2026, 12, 4), date(2027, 1, 1)),
            (date(2028, 2, 14), date(2028, 3, 1)),
        )
        for order, expected in cases:
            with self.subTest(order=order):
                self.assertEqual(billing_commencement('institute', order), expected)

    def test_allottee_opening_is_the_actual_start(self):
        order, opening = date(2026, 5, 20), date(2026, 6, 18)
        self.assertIsNone(billing_commencement('allottee', order))
        self.assertEqual(billing_commencement('allottee', order, opening), opening)

    def test_first_month_and_holiday_overlap(self):
        result = holiday_rent(3000, 2026, 6, billable_from=date(2026, 6, 16))
        self.assertEqual(result['applicable_rent'], Decimal('1500'))
        result = holiday_rent(3000, 2026, 6, date(2026, 6, 14), date(2026, 6, 18),
                              billable_from=date(2026, 6, 16))
        self.assertEqual((result['closed_days'], result['waiver_amount'], result['applicable_rent']),
                         (3, Decimal('300'), Decimal('1200')))
        result = holiday_rent(3000, 2026, 6, billable_from=date(2026, 6, 18))
        self.assertEqual(result['applicable_rent'], Decimal('1300'))

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from estate_app.models import Allotment, Bill, SecurityMovement, SystemSettings, Tenant


class AllotmentDocumentsTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_superuser('document-clerk')
        self.api = APIClient()
        self.api.force_authenticate(user)
        self.tenant = Tenant.objects.create(name='Example shop', type='Shop', gst_applicable=False)
        self.url = f'/api/tenants/{self.tenant.pk}/'
        self.contract = {
            'tender_reference': 'Tender 39', 'tender_selection': 'H1',
            'tender_finalised_on': '2026-05-19',
            'offer_reference': 'Offer 12', 'offer_issued_on': '2026-05-20',
            'offer_communicated_on': '2026-05-22',
            'deposit_voucher': {'reference': 'MRV 17', 'effective_date': '2026-05-28',
                                'transaction_id': 'Example TX', 'amount': '9000.00'},
            'award_reference': 'Order 15', 'letter_issued_on': '2026-05-31',
            'start_date': '2026-05-31', 'end_date': '2026-12-31',
            'construction_basis': 'institute', 'rent_basis': 'flat',
            'accepted_rate_amount': '3000.00',
        }

    def finalize(self, **changes):
        response = self.api.patch(self.url, {'contract': {**self.contract, **changes},
            'change_reason': 'Record reviewed allotment documents'}, format='json')
        self.assertEqual(response.status_code, 200, response.content)
        return Allotment.objects.get(tenant=self.tenant)

    def test_draft_then_final_order_creates_one_attributed_deposit(self):
        early = {key: value for key, value in self.contract.items() if key.startswith(('tender_', 'offer_'))}
        response = self.api.patch(self.url, {'contract': {**early, 'in_progress': True,
            'deposit_voucher': {'reference': 'MRV 17'}}, 'change_reason': 'Save offer evidence'}, format='json')
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()['contract_draft']['fields']['deposit_voucher']['reference'], 'MRV 17')
        self.assertFalse(Allotment.objects.exists())
        self.assertFalse(SecurityMovement.objects.exists())
        award = self.finalize()
        self.assertEqual(award.offer_deposit_due_on, date(2026, 5, 29))
        self.assertEqual(award.billing_commences_on, date(2026, 6, 16))
        voucher = SecurityMovement.objects.get(original_award=award)
        self.assertEqual((voucher.reference, voucher.transaction_id, voucher.amount),
                         ('MRV 17', 'Example TX', Decimal('9000.00')))
        self.assertFalse(Tenant.objects.get(pk=self.tenant.pk).contract_draft)

    def test_admin_defaults_apply_to_new_terms_and_keep_original_calculations(self):
        rules = SystemSettings.get_settings()
        rules.institute_wait_days = 3
        rules.institute_billing_cutoff_day = 10
        rules.offer_deposit_days = 5
        rules.save()
        award = self.finalize()
        self.assertEqual(award.billing_commences_on, date(2026, 6, 11))
        self.assertEqual(award.offer_deposit_due_on, date(2026, 5, 27))
        self.assertEqual(self.bill(award, 6).json()['rent'], '2000.00')
        rules.institute_wait_days = 40
        rules.offer_deposit_days = 1
        rules.save()
        award.refresh_from_db()
        self.assertEqual(award.billing_commences_on, date(2026, 6, 11))
        self.assertEqual(award.offer_deposit_due_on, date(2026, 5, 27))

    def test_dashboard_uses_the_current_expiry_window(self):
        award = self.finalize()
        rules = SystemSettings.get_settings()
        with patch('django.utils.timezone.localdate', return_value=date(2026, 12, 20)):
            for days in (10, 11):
                rules.expiry_alert_days = days
                rules.save(update_fields=['expiry_alert_days'])
                response = self.api.get('/api/estate/attention/')
                self.assertEqual(response.status_code, 200, response.content)
                ending = [row['allotment'] for row in response.json()['results'] if row['kind'] == 'ending']
                self.assertEqual(ending, [award.pk] if days == 11 else [])

    def test_legacy_bills_keep_their_own_receipt_deadline_and_note(self):
        from estate_app.views.invoices.context import legacy_note

        older = Bill.objects.create(tenant=self.tenant, year=2026, month=1, rent=100)
        rules = SystemSettings.get_settings()
        rules.legacy_payment_days = 9
        rules.save()
        later = Bill.objects.create(tenant=self.tenant, year=2026, month=2, rent=100)
        for bill, due in ((older, date(2026, 5, 25)), (later, date(2026, 5, 29))):
            bill.issue_date = date(2026, 5, 20)
            bill.save(update_fields=['issue_date'])
            bill.refresh_from_db()
            self.assertEqual(bill.due_date, due)
        self.assertIn('9 calendar days after confirmed receipt', legacy_note(later, rules))

    def bill(self, award, month, **changes):
        data = {'tenant': self.tenant.pk, 'allotment': award.pk,
                'year': 2026, 'month': month, 'full_month_rent': '3000.00'}
        return self.api.post('/api/bills/', {**data, **changes}, format='json')

    def test_institute_billing_restricts_period_and_snapshots_prorated_rent(self):
        award = self.finalize()
        self.assertEqual(self.bill(award, 5).status_code, 400)
        response = self.bill(award, 6, electric='100.00', holiday_start_date='2026-06-14',
                             holiday_end_date='2026-06-18')
        self.assertEqual(response.status_code, 201, response.content)
        bill = Bill.objects.get(pk=response.json()['id'])
        self.assertEqual((bill.billing_start_snapshot, bill.rent, bill.holiday_waiver, bill.electric),
                         (date(2026, 6, 16), Decimal('1200'), Decimal('300'), Decimal('100')))
        self.assertEqual(self.bill(award, 7).json()['rent'], '3000.00')
        award.letter_issued_on = date(2026, 6, 1)
        award.start_date = date(2026, 6, 1)
        award.save()
        bill.notes = 'Historical note'
        bill.save(update_fields=['notes'])
        bill.refresh_from_db()
        self.assertEqual((bill.billing_start_snapshot, bill.rent), (date(2026, 6, 16), Decimal('1200')))

    def test_allottee_billing_waits_for_actual_retail_opening(self):
        award = self.finalize(construction_basis='allottee')
        self.assertEqual(self.bill(award, 6).status_code, 400)
        response = self.api.patch(f'/api/allotments/{award.pk}/',
            {'retail_commenced_on': '2026-06-18', 'change_reason': 'Retail commenced'}, format='json')
        self.assertEqual(response.status_code, 200, response.content)
        june = self.bill(award, 6)
        self.assertEqual(june.status_code, 201, june.content)
        self.assertEqual(june.json()['rent'], '1300.00')
