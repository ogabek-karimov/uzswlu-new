"""HEMIS sinxronlash: fakultetda o'qitiladigan fanlar o'quv rejalaridan (faqat so'nggi o'quv yili, takrorlanmasdan)."""
from django.test import TestCase

from apps.api.builders_site import _subjects
from apps.hemis.sync import subjects_by_faculty


class FakeApi:
    def __init__(self, curricula, subjects):
        self.curricula, self.subjects = curricula, subjects

    def items(self, path, **kw):
        if path == 'data/curriculum-list':
            return self.curricula
        return self.subjects.get(kw.get('_curriculum'), [])


def cur(i, fac, year, kind='Bakalavr'):
    return {'id': i, 'department': {'id': fac}, 'educationYear': {'code': year}, 'educationType': {'name': kind}}


def subj(name, dep='Grammatika kafedrasi', credit=4):
    return {'subject': {'name': name}, 'department': {'name': dep}, 'credit': credit}


class SubjectsSyncTests(TestCase):
    def test_latest_year_dedup_and_levels(self):
        api = FakeApi(
            [cur(1, 10, '2024'), cur(2, 10, '2025'), cur(3, 10, '2025'), cur(4, 10, '2025', 'Magistratura'), cur(5, 99, '2025')],
            {1: [subj('Eski fan')], 2: [subj('Amaliy grammatika')], 3: [subj('amaliy  grammatika'), subj('Tarjima nazariyasi')],
             4: [subj('Ilmiy tadqiqot metodologiyasi', credit=6)], 5: [subj('Boshqa fakultet')]},
        )
        out = subjects_by_faculty(api, {'10'})
        self.assertEqual(set(out), {'10'})
        rows = out['10']
        self.assertEqual([(r['level'], r['name']) for r in rows], [
            ('bachelor', 'Amaliy grammatika'), ('bachelor', 'Tarjima nazariyasi'), ('master', 'Ilmiy tadqiqot metodologiyasi'),
        ])
        self.assertEqual(rows[2]['credit'], 6)
        self.assertEqual(rows[0]['department'], 'Grammatika kafedrasi')

    def test_api_error_gives_empty(self):
        class Broken:
            def items(self, path, **kw):
                raise RuntimeError('HEMIS yo‘q')
        self.assertEqual(subjects_by_faculty(Broken(), {'10'}), {})

    def test_builder_normalises_lang_dict_and_list(self):
        row = {'name': 'Fonetika', 'level': 'bachelor', 'department': None, 'credit': 3}
        self.assertEqual(_subjects({'uz': [row], 'ru': []}, 'uz'), [row])
        self.assertEqual(_subjects([row], 'en'), [row])
        self.assertEqual(_subjects(None, 'uz'), [])
