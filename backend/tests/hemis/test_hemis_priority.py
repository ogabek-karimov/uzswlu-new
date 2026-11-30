"""Fakultet, kafedra va ta'lim yo'nalishlari HEMIS'dan; nom HEMIS'da bo'lsa — admin kiritgan boshqa nomdan ustuvor."""
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase

from apps.api.builders_site import faculty_out, prefer_hemis
from apps.hemis.sync import build_snapshot, programs_of
from apps.structure.models import Department, Faculty, Program


def cur(i, fac, spec_code, spec_name, kind='Bakalavr', form='Kunduzgi', year='2025'):
    return {'id': i, 'department': {'id': fac}, 'educationYear': {'code': year}, 'educationType': {'name': kind},
            'educationForm': {'name': form}, 'specialty': {'code': spec_code, 'name': spec_name}}


class ProgramsFromCurriculaTests(SimpleTestCase):
    def test_unique_by_code_level_form(self):
        rows = programs_of([
            cur(1, 10, '60230100', 'Filologiya va tillarni o‘qitish'),
            cur(2, 10, '60230100', 'Filologiya  va tillarni o‘qitish'),             # takror (boshqa guruh rejasi)
            cur(3, 10, '60230100', 'Filologiya va tillarni o‘qitish', form='Sirtqi'),
            cur(4, 10, '70230101', 'Lingvistika', kind='Magistratura'),
            cur(5, 10, '', ''),                                                    # nomsiz — tashlanadi
        ])
        self.assertEqual([(p['code'], p['level'], p['formId'], p['years']) for p in rows], [
            ('60230100', 'bachelor', 'day', 4), ('60230100', 'bachelor', 'distance', 5), ('70230101', 'master', 'day', 2),
        ])


class FakeApi:
    def __init__(self, data):
        self.data = data

    def items(self, path, **kw):
        if path == 'data/curriculum-subject-list':
            return []
        return self.data[path]

    def total(self, path, **kw):
        return 0


class SnapshotProgramsTests(TestCase):
    def test_snapshot_has_programs_and_count(self):
        Faculty.objects.create(slug='tarjima', name={'uz': 'Tarjimonlik'}, hemis_id='10')
        api = FakeApi({
            'data/department-list': [{'id': 10, 'name': 'Tarjimonlik fakulteti', 'structureType': {'code': '11'}}],
            'data/employee-list': [],
            'data/curriculum-list': [cur(1, 10, '60230300', 'Tarjima nazariyasi va amaliyoti'), cur(2, 10, '1', 'Eski', year='2020')],
        })
        (f,) = build_snapshot(api)['faculties']
        self.assertEqual([p['title'] for p in f['programs']['uz']], ['Tarjima nazariyasi va amaliyoti'])
        self.assertEqual(f['stats']['programs'], 1)


class PreferHemisTests(SimpleTestCase):
    def test_rules(self):
        hemis = {'uz': 'Ingliz tili grammatikasi kafedrasi', 'ru': 'Ingliz tili grammatikasi kafedrasi'}
        own = {'uz': 'Grammatika kafedrasi', 'ru': 'Кафедра грамматики'}
        self.assertEqual(prefer_hemis(hemis, own, 'uz'), 'Ingliz tili grammatikasi kafedrasi')   # HEMIS ustuvor
        self.assertEqual(prefer_hemis(hemis, own, 'ru'), 'Кафедра грамматики')                  # tarjima — admin'dan
        self.assertEqual(prefer_hemis(hemis, {'uz': 'X'}, 'en'), 'Ingliz tili grammatikasi kafedrasi')
        self.assertEqual(prefer_hemis(None, own, 'uz'), 'Grammatika kafedrasi')                  # HEMIS'da yo'q — admin


class FakeClient:
    def __init__(self, faculty):
        self._f = faculty

    def faculty(self, slug):
        return self._f


class FacultyOutPriorityTests(TestCase):
    def setUp(self):
        self.f = Faculty.objects.create(slug='tarjima', name={'uz': 'Tarjima fakulteti (admin)', 'ru': 'Факультет перевода'})
        Department.objects.create(hemis_id='20', name={'uz': 'Admin nomi', 'en': 'Department of Translation Theory'})
        Program.objects.create(code='60230300', title={'uz': 'Admin yozgan nom', 'ru': 'Теория и практика перевода'},
                               level='bachelor', form='day', years=4, faculty=self.f)
        Program.objects.create(code='99999999', title={'uz': 'HEMIS’da yo‘q yo‘nalish'}, faculty=self.f)
        self.hemis = {
            'name': {'uz': 'Tarjimonlik fakulteti'},
            'departments': [{'id': '20', 'name': {'uz': 'Tarjima nazariyasi kafedrasi'}, 'head': None}],
            'programs': {'uz': [{'code': '60230300', 'title': 'Tarjima nazariyasi va amaliyoti', 'level': 'bachelor', 'formId': 'day', 'years': 4}]},
        }

    def out(self, lang, hemis=None):
        with patch('apps.api.builders_site.get_client', return_value=FakeClient(self.hemis if hemis is None else hemis)):
            return faculty_out(self.f, lang)

    def test_hemis_names_win_in_uz(self):
        o = self.out('uz')
        self.assertEqual(o['name'], 'Tarjimonlik fakulteti')
        self.assertEqual([d['name'] for d in o['departments']], ['Tarjima nazariyasi kafedrasi'])
        self.assertEqual([(p['code'], p['title'], p['form']) for p in o['programs']],
                         [('60230300', 'Tarjima nazariyasi va amaliyoti', 'Kunduzgi')])   # admin'dagi ortiqcha yo'nalish yo'q

    def test_admin_translations_for_other_languages(self):
        o = self.out('ru')
        self.assertEqual(o['name'], 'Факультет перевода')
        self.assertEqual(o['programs'][0]['title'], 'Теория и практика перевода')
        self.assertEqual(o['programs'][0]['form'], 'Очная')
        self.assertEqual(self.out('en')['departments'][0]['name'], 'Department of Translation Theory')

    def test_admin_programs_when_hemis_has_none(self):
        o = self.out('uz', hemis={})
        self.assertEqual(o['name'], 'Tarjima fakulteti (admin)')
        self.assertEqual({p['code'] for p in o['programs']}, {'60230300', '99999999'})
