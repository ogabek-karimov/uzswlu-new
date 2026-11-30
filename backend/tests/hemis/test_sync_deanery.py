"""HEMIS sinxronlash: fakultet dekanati HEMIS'dagi fakultet xodimlaridan olinadi (saytda qo'lda kiritilmaydi)."""
from django.test import TestCase

from apps.hemis.sync import build_snapshot
from apps.structure.models import Faculty


def emp(i, name, dep, pos, status='11'):
    return {'id': i, 'full_name': name, 'image': f'https://h/{i}.jpg', 'employeeStatus': {'code': status},
            'department': {'id': dep, 'name': 'x'}, 'staffPosition': {'name': pos}}


class FakeApi:
    def __init__(self, departments, employees):
        self.data = {'data/department-list': departments, 'data/employee-list': employees}

    def items(self, path, **kw):
        return self.data[path]

    def total(self, path, **kw):
        return 0


class DeanerySyncTests(TestCase):
    def test_deanery_from_hemis_faculty_staff(self):
        Faculty.objects.create(slug='ingliz', name={'uz': 'Ingliz filologiyasi'}, hemis_id='10')
        deps = [{'id': 10, 'name': 'Ingliz filologiyasi', 'structureType': {'code': '11'}},
                {'id': 20, 'name': 'Grammatika kafedrasi', 'structureType': {'code': '12'}, 'parent': {'id': 10}}]
        emps = [
            emp(1, 'Dekan Ali', 10, 'Dekan'),
            emp(2, 'Zokirov Bek', 10, 'Metodist'),
            emp(3, 'Aliyeva Gul', 10, "Dekan o'rinbosari (yoshlar bilan ishlash)"),
            emp(4, 'Mudir Vali', 20, 'Kafedra mudiri'),            # kafedra xodimi — dekanatga kirmaydi
            emp(5, 'Ketgan Xodim', 10, 'Dispetcher', status='14'),  # ishdan bo'shagan
        ]
        snap = build_snapshot(FakeApi(deps, emps))
        (f,) = snap['faculties']
        self.assertEqual(f['dean']['uz']['name'], 'Dekan Ali')
        deanery = f['deanery']['uz']
        self.assertEqual([p['name'] for p in deanery], ['Aliyeva Gul', 'Zokirov Bek'])   # o'rinbosar birinchi
        self.assertEqual(deanery[0]['staffId'], '3')                                      # profil sahifasiga havola
        self.assertEqual(deanery[1]['role'], 'Metodist')
        self.assertEqual(f['deanery']['ru'], deanery)
