"""Qidiruv chegarasi (THROTTLE_SEARCH) tashrifchi bo'yicha: sayt serveri (Nuxt) token bilan so'raydi va tashrifchining IP'sini
`X-Forwarded-For` da uzatadi (frontend/server/utils/backend.ts). Chegara butun saytga emas, har bir odamga qo'llanadi."""
from django.conf import settings
from django.core.cache import cache
from django.test import TestCase, override_settings

URL = '/api/search'


def rest(**over):
    rf = settings.REST_FRAMEWORK
    return {**rf, 'NUM_PROXIES': 1, 'DEFAULT_THROTTLE_RATES': {**rf['DEFAULT_THROTTLE_RATES'], 'search': '3/min'}, **over}


@override_settings(API_TOKEN='sayt-token', DEBUG=False, REST_FRAMEWORK=rest())
class SearchThrottleTests(TestCase):
    def setUp(self):
        cache.clear()

    def get(self, ip, q='til'):
        return self.client.get(URL, {'q': q, 'lang': 'uz'}, HTTP_AUTHORIZATION='Bearer sayt-token', HTTP_X_FORWARDED_FOR=ip)

    def test_limit_is_per_visitor(self):
        for i in range(3):
            self.assertEqual(self.get('203.0.113.1', f'til{i}').status_code, 200)
        self.assertEqual(self.get('203.0.113.1', 'til9').status_code, 429)       # shu tashrifchi — chegarada
        self.assertEqual(self.get('203.0.113.2', 'til9').status_code, 200)       # boshqa tashrifchi — erkin

    def test_without_forwarded_ip_all_share_one_bucket(self):
        """IP uzatilmasa hammasi sayt serveri IP'si — shuning uchun Nuxt uni albatta uzatishi kerak."""
        for i in range(3):
            self.assertEqual(self.client.get(URL, {'q': f'a{i}x', 'lang': 'uz'}, HTTP_AUTHORIZATION='Bearer sayt-token').status_code, 200)
        self.assertEqual(self.client.get(URL, {'q': 'boshqa', 'lang': 'uz'}, HTTP_AUTHORIZATION='Bearer sayt-token').status_code, 429)
