"""Fakultet va kafedra ma'lumot bo'limlari (qolib), eski saytdan to'ldirish va kafedra sahifasi API'si."""
from unittest.mock import patch

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase

from apps.structure.info import DEPARTMENT_TEMPLATE, FACULTY_TEMPLATE, clean_sections, sections_admin, sections_out
from apps.structure.info_seed import fill_departments, fill_faculties, fold
from apps.structure.models import Department, Faculty


class CleanSectionsTests(SimpleTestCase):
    def test_template_order_sanitize_and_custom(self):
        out = clean_sections([
            {'key': 'partners', 'html': {'uz': '<p>Hamkorlar</p><script>alert(1)</script>'}},
            {'key': 'custom-1', 'title': {'uz': 'Kafedra shiori'}, 'html': {'uz': '<p>Ezgu fikr</p>'}},
            {'key': 'history', 'html': {'uz': '<p>Tarix</p>', 'ru': '<p> </p>'}},
            {'key': 'unknown', 'html': {'uz': '<p>x</p>'}},                   # qolibda yo'q kalit
            {'key': 'goals', 'html': {'uz': '<p>&nbsp;</p>'}},                # bo'sh matn
            {'key': 'custom-2', 'title': {'ru': 'Без узбекского'}, 'html': {'uz': '<p>y</p>'}},  # o'zbekcha nomsiz
        ], DEPARTMENT_TEMPLATE)
        self.assertEqual([s['key'] for s in out], ['history', 'partners', 'custom-1'])
        self.assertNotIn('script', out[1]['html']['uz'])
        self.assertEqual(set(out[0]['html']), {'uz'})

    def test_site_output_and_admin_template(self):
        stored = clean_sections([{'key': 'history', 'html': {'uz': '<p>Tarix</p>'}}, {'key': 'custom-1', 'title': {'uz': 'Shior', 'ru': 'Девиз'}, 'html': {'uz': '<p>a</p>'}}], DEPARTMENT_TEMPLATE)
        ru = sections_out(stored, 'department', 'ru')
        self.assertEqual([(s['title'], s['html']) for s in ru], [('О кафедре', '<p>Tarix</p>'), ('Девиз', '<p>a</p>')])   # tarjima yo'q — o'zbekchasi
        admin = sections_admin(stored, 'department')
        self.assertEqual(len(admin), len(DEPARTMENT_TEMPLATE) + 1)                     # bo'sh qolib bo'limlari ham
        self.assertTrue(admin[-1]['custom'])
        self.assertEqual([s['key'] for s in sections_admin([], 'faculty')], [t['key'] for t in FACULTY_TEMPLATE])

    def test_fold_ignores_alphabet_and_suffix(self):
        self.assertEqual(fold('Ingliz tilini o‘qitish metodikasi №1 kafedrasi'), fold("Ingliz tilini öqitish metodikasi 1"))


class FakeClient:
    def __init__(self, faculties):
        self.f = faculties

    def faculty(self, slug):
        return self.f.get(slug)


class FillFromSeedTests(TestCase):
    def test_faculty_fill_only_empty(self):
        f = Faculty.objects.create(slug='translation', name={'uz': 'Tarjimonlik'})
        g = Faculty.objects.create(slug='english-1', name={'uz': 'Ingliz 1'}, sections=[{'key': 'history', 'html': {'uz': '<p>Admin matni</p>'}}])
        fill_faculties()
        f.refresh_from_db(), g.refresh_from_db()
        self.assertIn('history', [s['key'] for s in f.sections])
        self.assertEqual(g.sections[0]['html']['uz'], '<p>Admin matni</p>')          # admin kiritgani — tegilmaydi

    def test_departments_matched_by_name_once(self):
        Faculty.objects.create(slug='translation', name={'uz': 'Tarjimonlik'})
        client = FakeClient({'translation': {'departments': [
            {'id': '501', 'name': {'uz': 'Ingliz tili tarjima nazariyasi kafedrasi'}},
            {'id': '502', 'name': {'uz': 'Eski saytda yo‘q kafedra'}},
        ]}})
        self.assertEqual(fill_departments(client), 1)
        d = Department.objects.get(hemis_id='501')
        self.assertEqual(d.faculty_slug, 'translation')
        self.assertTrue(d.sections and d.info_seeded)
        self.assertTrue(d.name.get('ru'))                                             # ruscha nomi eski saytdan
        self.assertFalse(Department.objects.filter(hemis_id='502').exists())
        d.sections = []
        d.save()
        self.assertEqual(fill_departments(client), 0)                                 # admin o'chirgani qaytmaydi
        d.refresh_from_db()
        self.assertEqual(d.sections, [])


class DepartmentPageApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.f = Faculty.objects.create(slug='translation', name={'uz': 'Tarjimonlik fakulteti'})
        self.hemis = {'name': {'uz': 'Tarjimonlik fakulteti'}, 'departments': [
            {'id': '501', 'name': {'uz': 'Ingliz tili tarjima nazariyasi kafedrasi'}, 'head': 'Odilov B.'},
            {'id': '502', 'name': {'uz': 'Arab tili kafedrasi'}, 'head': None},
        ]}
        Department.objects.create(hemis_id='501', faculty_slug='translation', name={'uz': 'Admin nomi', 'ru': 'Кафедра теории перевода'},
                                  about={'uz': 'Qisqa ta’rif'}, room='214', email='tt@uzswlu.uz',
                                  sections=[{'key': 'history', 'html': {'uz': '<p>Tarix</p>'}}])

    def get(self, dep_id, lang='uz'):
        with patch('apps.api.builders_site.get_client', return_value=FakeClient({'translation': self.hemis})), \
                patch('apps.api.builders_site.department_staff_out', return_value=[]):
            return self.client.get(f'/api/site/faculties/translation/departments/{dep_id}', {'lang': lang})

    def test_department_page(self):
        r = self.get('501')
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data['name'], 'Ingliz tili tarjima nazariyasi kafedrasi')     # HEMIS ustuvor
        self.assertEqual(data['head'], 'Odilov B.')
        self.assertEqual(data['contact'], {'room': '214', 'ext': None, 'email': 'tt@uzswlu.uz'})
        self.assertEqual([(s['key'], s['title']) for s in data['sections']], [('history', 'Kafedra haqida')])
        self.assertEqual([o['id'] for o in data['others']], ['502'])
        self.assertEqual(self.get('501', 'ru').json()['name'], 'Кафедра теории перевода')

    def test_without_admin_record_and_404(self):
        data = self.get('502').json()
        self.assertEqual((data['about'], data['sections']), (None, []))
        self.assertEqual(self.get('999').status_code, 404)
