"""Swagger «Rollar» bo'limi va `x-roles` bazadagi rollardan: superadmin yaratgan rol ham, o'zgartirilgan ruxsat ham darhol ko'rinadi."""
from django.test import Client, TestCase

from apps.accounts.models import Role
from apps.api.builders_staff import people_with_profiles
from apps.structure.models import StaffProfile


def schema(q=''):
    return Client(HTTP_HOST='localhost').get(f'/api/schema/?format=json{q}').json()


class SwaggerRoleCatalogTests(TestCase):
    def setUp(self):
        Role.objects.update_or_create(slug='kutubxona', defaults={'name': 'Kutubxonachi', 'permissions': {'documents': ['read', 'create', 'update']}})

    def test_catalog_lists_db_roles_with_sections(self):
        cat = {r['slug']: r for r in schema()['x-role-catalog']}
        self.assertIn('superadmin', cat)
        self.assertNotIn('faculty', cat)  # olib tashlangan rol endi ko'rinmaydi
        lib = cat['kutubxona']
        self.assertEqual(lib['name'], 'Kutubxonachi')
        self.assertEqual([(s['key'], s['actions']) for s in lib['sections']], [('documents', ['read', 'create', 'update'])])

    def test_x_roles_follow_db_permissions(self):
        paths = schema()['paths']
        self.assertIn('kutubxona', paths['/api/cms/documents']['post']['x-roles'])
        self.assertNotIn('kutubxona', paths['/api/cms/documents/{id}']['delete']['x-roles'])
        self.assertNotIn('kutubxona', paths['/api/cms/videos']['post']['x-roles'])

    def test_role_filter_accepts_custom_role(self):
        paths = schema('&role=kutubxona')['paths']
        self.assertIn('post', paths['/api/cms/documents'])
        self.assertNotIn('/api/cms/videos', {p for p, i in paths.items() if 'post' in i})


class DeaneryProfileTests(TestCase):
    def test_hidden_staff_dropped_and_profile_photo_kept_link(self):
        StaffProfile.objects.create(hemis_id='11', hidden=True)
        StaffProfile.objects.create(hemis_id='12')
        out = people_with_profiles([
            {'staffId': '11', 'name': 'A', 'role': 'Dekan o‘rinbosari', 'photo': None},
            {'staffId': '12', 'name': 'B', 'role': 'Uslubchi', 'photo': 'h.jpg'},
            {'staffId': None, 'name': 'C', 'role': 'Xodim', 'photo': None},
        ])
        self.assertEqual([p['name'] for p in out], ['B', 'C'])
        self.assertEqual(out[0]['photo'], 'h.jpg')

    def test_contacts_from_cabinet_and_hours_from_faculty(self):
        StaffProfile.objects.create(hemis_id='13', contacts=[{'type': 'email', 'value': 'a@uzswlu.uz'}, {'type': 'mobile', 'value': '+998901112233'}])
        out = people_with_profiles([{'staffId': '13', 'name': 'D', 'role': 'Uslubchi', 'photo': None},
                                    {'staffId': None, 'name': 'E', 'role': 'Xodim', 'photo': None}], 'Dushanba – Juma 8:30 – 18:00')
        self.assertEqual(out[0]['email'], 'a@uzswlu.uz')
        self.assertIsNone(out[0]['phone'])  # shaxsiy mobil hech qachon chiqmaydi
        self.assertEqual([p['hours'] for p in out], ['Dushanba – Juma 8:30 – 18:00'] * 2)
        self.assertIsNone(out[1]['email'])
