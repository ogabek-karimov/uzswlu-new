"""Qabul sahifasi yo'nalishlari (/api/cms/panel/admission-programs): ro'yxat HEMIS'dan, admin tanlaydi — tanlov
`Program.in_admission` ga yoziladi va saytdagi qabul sahifasida (narxsiz) chiqadi; HEMIS'da yo'q eski yo'nalish — `extra`."""
from apps.api.builders_site import admission_out
from apps.structure.models import Program
from tests.support import SeededTestCase

URL = '/api/cms/panel/admission-programs'


class AdmissionProgramsTests(SeededTestCase):
    def setUp(self):
        super().setUp()
        self.client.defaults.update({'HTTP_ORIGIN': 'http://127.0.0.1:5173'})

    def test_anonymous_rejected(self):
        self.assertEqual(self.client.get(URL).status_code, 403)
        self.assertEqual(self.client.post(URL, data='{}', content_type='application/json').status_code, 403)

    def test_list_select_and_site(self):
        self.client.force_login(self.superadmin)
        r = self.client.get(URL)
        self.assertEqual(r.status_code, 200, r.content[:300])
        items = r.json()['items']
        self.assertTrue(items, 'HEMIS nusxasida yo‘nalishlar bo‘lishi kerak')
        self.assertTrue(all({'key', 'code', 'title', 'level', 'formId', 'faculty', 'years', 'show'} <= set(x) for x in items))
        self.assertEqual(len({x['key'] for x in items}), len(items))  # kalitlar takrorlanmaydi

        # Saytda yo'q bitta yo'nalishni yoqamiz, saytdagilarning hammasini o'chiramiz
        pick = next(x for x in items if not x['show'])
        body = {'items': [{'key': x['key'], 'show': x is pick, 'years': 3 if x is pick else x['years']} for x in items],
                'extra': [{'id': x['id'], 'show': False} for x in r.json()['extra']]}
        r = self.client.post(URL, data=body, content_type='application/json')
        self.assertEqual(r.status_code, 200, r.content[:300])
        self.assertEqual([x['key'] for x in r.json()['items'] if x['show']], [pick['key']])
        self.assertEqual(Program.objects.filter(in_admission=True).count(), 1)

        site = admission_out('uz')['programs']
        self.assertEqual(len(site), 1)
        self.assertEqual((site[0]['code'], site[0]['title'], site[0]['years']), (pick['code'], pick['title'], 3))
        self.assertNotIn('price', site[0])

    def test_unknown_keys_ignored_and_extra(self):
        self.client.force_login(self.superadmin)
        legacy = Program.objects.create(code='99999999', title={'uz': 'Qo‘lda kiritilgan'}, level='bachelor', in_admission=True)
        extra = self.client.get(URL).json()['extra']
        self.assertIn(legacy.pk, [x['id'] for x in extra])
        before = Program.objects.count()
        r = self.client.post(URL, data={'items': [{'key': 'yoq|0|bachelor|day', 'show': True}], 'extra': [{'id': legacy.pk, 'show': False}]},
                             content_type='application/json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Program.objects.count(), before)   # noma'lum kalit — yozuv yaratilmaydi
        legacy.refresh_from_db()
        self.assertFalse(legacy.in_admission)
