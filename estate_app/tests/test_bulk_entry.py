
from datetime import date
from decimal import Decimal
from io import BytesIO
from xml.etree import ElementTree as ET

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from openpyxl import load_workbook
from rest_framework.test import APIClient

from estate_app.models import Allotment, Bill, RentRevision, Tenant


class BulkEntryTests(TestCase):
    def setUp(self):
        self.api = APIClient()
        self.api.force_authenticate(get_user_model().objects.create_user('bulk-operator'))

    def upload(self, template_url, format_type, entries, query=''):
        response = self.api.get(f'{template_url}?format_type={format_type}{query}')
        self.assertEqual(response.status_code, 200)
        if format_type == 'xlsx':
            stream = BytesIO(response.content)
            workbook = load_workbook(stream)
            sheet = workbook.active
            if not query:
                sheet.append([entries.get(cell.value) for cell in sheet[1]])
            else:
                for cell in sheet[1]:
                    if cell.value in entries:
                        sheet.cell(2, cell.column, entries[cell.value])
            stream = BytesIO()
            workbook.save(stream)
            content = stream.getvalue()
        else:
            root = ET.fromstring(response.content)
            for name, value in entries.items():
                root[0].find(name).text = str(value)
            content = ET.tostring(root)
        return SimpleUploadedFile(f'template.{format_type}', content)

    def post_batch(self, prefix, data, format='json'):
        response = self.api.post(prefix + '-preview/', data, format=format)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(response.data['valid'], response.data)
        if format == 'multipart':
            data['file'].seek(0)
        response = self.api.post(prefix + '-confirm/', {
            **data, 'confirmation': response.data['confirmation'],
        }, format=format)
        self.assertEqual(response.status_code, 201, response.data)
        return response

    def test_allotment_profiles_from_grid_and_both_templates(self):
        url = '/api/tenants/bulk'
        rows = [{'name': 'Example Books', 'type': 'Shop', 'allotment_description': 'Unit 1'},
                {'name': 'Example Books', 'type': 'Shop', 'allotment_description': 'Unit 2'}]
        self.assertEqual(self.post_batch(url, {'rows': rows}).data['created_count'], 2)
        for format_type in ('xlsx', 'xml'):
            file = self.upload(url + '-template/', format_type, {
                'name': f'Demo {format_type}', 'type': 'Canteen', 'contact': '01234',
            })
            self.post_batch(url, {'file': file}, format='multipart')
            self.assertEqual(Tenant.objects.get(name=f'Demo {format_type}').contact, '01234')
        self.assertEqual(Tenant.objects.count(), 4)
        self.assertFalse(Allotment.objects.exists())

    def test_allotment_bad_row_and_modified_preview_cannot_save(self):
        url = '/api/tenants/bulk'
        good = {'name': 'Sample', 'type': 'Office'}
        preview = self.api.post(url + '-preview/', {'rows': [good, {'name': 'Missing type'}]}, format='json')
        self.assertFalse(preview.data['valid'])
        self.assertIn('type', preview.data['rows'][1]['errors'])
        preview = self.api.post(url + '-preview/', {'rows': [good]}, format='json')
        rejected = self.api.post(url + '-confirm/', {
            'rows': [{**good, 'name': 'Different'}], 'confirmation': preview.data['confirmation'],
        }, format='json')
        self.assertEqual(rejected.status_code, 409)
        self.assertFalse(Tenant.objects.exists())

    def create_term(self, name='Utility allottee'):
        tenant = Tenant.objects.create(name=name, type='Shop')
        return Allotment.objects.create(
            tenant=tenant, award_reference='Example order', letter_issued_on=date(2026, 1, 1),
            start_date=date(2026, 1, 1), end_date=date(2026, 12, 31), rent_basis='flat',
        )

    def test_utilities_use_the_rent_schedule_in_all_three_entry_modes(self):
        term = self.create_term()
        other = self.create_term('Z unused prefilled term')
        for effective, amount in ((date(2026, 1, 1), 1200), (date(2026, 4, 1), 1500)):
            RentRevision.objects.create(original_award=term, effective_date=effective, rate=amount,
                                        approval_reference='Example approval', reason='Recorded rent')
        url = '/api/bills/monthly-utility'
        rows = [{'allotment': term.pk, 'electric': '32.10', 'electric_reading': '100 to 112', 'water': '15.10'}]
        self.post_batch(url, {'year': 2026, 'month': 2, 'rows': rows})
        for month, format_type in ((4, 'xlsx'), (5, 'xml')):
            self.post_batch(url, {'year': 2026, 'month': month, 'file': self.upload(
                url + '-template/', format_type, {'electric': '32.10', 'electric_reading': '100 to 112', 'water': '15.10'},
                f'&year=2026&month={month}',
            )}, format='multipart')
        bills = Bill.objects.order_by('month')
        self.assertEqual(list(bills.values_list('rent', flat=True)), [Decimal('1200'), Decimal('1500'), Decimal('1500')])
        self.assertFalse(Bill.objects.filter(allotment=other).exists())
        for bill in bills:
            self.assertEqual((bill.electric, bill.water, bill.electric_reading),
                             (Decimal('32.10'), Decimal('15.10'), '100 to 112'))
        preview = self.api.post(url + '-preview/', {'year': 2026, 'month': 4, 'rows': rows}, format='json')
        self.assertFalse(preview.data['valid'])
        self.assertIn('already has a bill', preview.data['rows'][0]['errors']['allotment'])

    def test_multiple_terms_are_confirmed_together_and_replay_creates_no_duplicates(self):
        terms = [self.create_term('First store'), self.create_term('Second store')]
        for term in terms:
            RentRevision.objects.create(original_award=term, effective_date=date(2026, 1, 1), rate=1400,
                                        approval_reference='Example approval', reason='Recorded rent')
        url = '/api/bills/monthly-utility'
        payload = {'year': 2026, 'month': 3, 'rows': [
            {'allotment': term.pk, 'electric': index * 10, 'water': 0} for index, term in enumerate(terms)
        ]}
        preview = self.api.post(url + '-preview/', payload, format='json')
        self.assertTrue(preview.data['valid'], preview.data)
        self.assertFalse(Bill.objects.exists())
        payload['confirmation'] = preview.data['confirmation']
        saved = self.api.post(url + '-confirm/', payload, format='json')
        self.assertEqual(saved.status_code, 201, saved.data)
        self.assertEqual(saved.data['created_count'], 2)
        replay = self.api.post(url + '-confirm/', payload, format='json')
        self.assertEqual(replay.status_code, 409)
        self.assertEqual(Bill.objects.count(), 2)

    def test_utilities_without_rent_and_xml_entities_are_rejected(self):
        term = self.create_term()
        url = '/api/bills/monthly-utility'
        preview = self.api.post(url + '-preview/', {
            'year': 2026, 'month': 3, 'rows': [{'allotment': term.pk, 'electric': 0, 'water': 0}],
        }, format='json')
        self.assertFalse(preview.data['valid'])
        self.assertIn('rent_revision', preview.data['rows'][0]['errors'])
        blocked = self.api.post('/api/tenants/bulk-preview/', {'file': SimpleUploadedFile(
            'allotments.xml', b'<!DOCTYPE allotments [<!ENTITY x "entity">]><allotments/>',
        )}, format='multipart')
        self.assertEqual(blocked.status_code, 400)
        self.assertFalse(Bill.objects.exists())
