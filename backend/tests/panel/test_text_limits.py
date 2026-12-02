"""Admin juda uzun yoki ro'yxatda yo'q qiymat yuborsa — «500 server xatosi» emas, tushunarli 400 xabar (apps/panel/views.py: check_text_fields).
Topilgan 2026-12-02: rahbariyat «Turi» maydoniga 10 belgidan uzun qiymat → baza DataError → admin 500 ko'rardi."""
from apps.content.models import Leader
from tests.panel.test_collections import PanelBase


class TextLimitTests(PanelBase):
    def setUp(self):
        super().setUp()
        self.leader = Leader.objects.create(kind='prorector', name='Sinov Prorektor', role={'uz': 'Prorektor'})

    def test_too_long_value_is_400_not_500(self):
        r = self.send('patch', f'/api/cms/leaders/{self.leader.pk}', {'phone': '9' * 60})
        self.assertEqual(r.status_code, 400, r.content[:300])
        self.assertIn('Telefon', self.j(r)['errors'][0]['message'])
        self.leader.refresh_from_db()
        self.assertEqual(self.leader.phone, '')          # hech narsa saqlanmadi

    def test_unknown_choice_is_rejected(self):
        r = self.send('patch', f'/api/cms/leaders/{self.leader.pk}', {'kind': 'boss'})
        self.assertEqual(r.status_code, 400, r.content[:300])
        self.leader.refresh_from_db()
        self.assertEqual(self.leader.kind, 'prorector')

    def test_valid_value_still_saves(self):
        r = self.send('patch', f'/api/cms/leaders/{self.leader.pk}', {'kind': 'rector', 'phone': '+998 71 000 00 00'})
        self.assertEqual(r.status_code, 200, r.content[:300])
        self.leader.refresh_from_db()
        self.assertEqual((self.leader.kind, self.leader.phone), ('rector', '+998 71 000 00 00'))
