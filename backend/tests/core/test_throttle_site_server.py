"""Sayt serveri (Nuxt) to'g'ri API_TOKEN bilan kelsa — `open`/`public` chegaralari qo'llanmaydi (apps/core/throttles.py).

Nuxt'ning keshlanadigan handlerlari tashrifchi IP'sini uzata olmaydi: hammasi sayt serveri IP'sidan bitta «tashrifchi» bo'lib
ketardi va 300 kishilik sinovda `/api/site/*` 579 marta 429 oldi. Tokensiz (to'g'ridan-to'g'ri API'ga) — chegara saqlanadi;
qidiruv (`search`) esa token bilan ham IP bo'yicha qoladi."""
from types import SimpleNamespace

from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.core.cache import cache
from django.test import RequestFactory, SimpleTestCase, override_settings

from apps.core.throttles import ScopedThrottle, is_site_server

LOCMEM = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache', 'LOCATION': 'throttle-site-server'}}


def rest(**rates):
    rf = settings.REST_FRAMEWORK
    return {**rf, 'DEFAULT_THROTTLE_RATES': {**rf['DEFAULT_THROTTLE_RATES'], **rates}}


def req(token=None):
    extra = {'HTTP_AUTHORIZATION': f'Bearer {token}'} if token else {}
    r = RequestFactory().get('/api/site/menu', REMOTE_ADDR='172.23.0.4', **extra)
    r.user = AnonymousUser()
    return r


def passed(scope, token=None, n=5):
    view = SimpleNamespace(throttle_scope=scope)
    return sum(ScopedThrottle().allow_request(req(token), view) for _ in range(n))


@override_settings(CACHES=LOCMEM, DEBUG=False, API_TOKEN='yangi,eski', REST_FRAMEWORK=rest(open='2/min', public='2/min', search='2/min'))
class SiteServerThrottleTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def test_token_bilan_open_va_public_cheklanmaydi(self):
        self.assertEqual(passed('open', 'yangi'), 5)
        self.assertEqual(passed('public', 'eski'), 5)   # almashtirish paytidagi eski token ham

    def test_tokensiz_yoki_notogri_token_cheklanadi(self):
        self.assertEqual(passed('open'), 2)
        cache.clear()
        self.assertEqual(passed('open', 'soxta'), 2)

    def test_qidiruv_token_bilan_ham_cheklanadi(self):
        self.assertEqual(passed('search', 'yangi'), 2)

    @override_settings(API_TOKEN='')
    def test_api_token_bosh_bolsa_imtiyoz_yoq(self):
        self.assertFalse(is_site_server(req('nimadir')))
        self.assertEqual(passed('open', 'nimadir'), 2)
