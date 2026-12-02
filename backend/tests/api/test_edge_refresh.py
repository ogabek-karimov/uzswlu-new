"""Kontent o'zgarganda Nuxt/nginx keshini yangilash (apps/api/edge.py)."""
import json
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from apps.api import edge
from apps.api.common import bump_content_version


class _Resp:
    def __init__(self, body=b''): self.body = body
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self, n=-1): return self.body


ON = dict(EDGE_PURGE_URL='http://frontend:3000/api/_purge', EDGE_REFRESH_URLS=['http://nginx/', 'http://nginx/ru'],
          EDGE_REFRESH_TOKEN='r-secret', API_TOKEN='tok-new,tok-old')


class EdgeRefreshTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    @override_settings(EDGE_PURGE_URL='', EDGE_REFRESH_URLS=[], EDGE_REFRESH_TOKEN='')
    def test_disabled_does_nothing(self):
        with mock.patch.object(edge.threading, 'Thread') as th:
            self.assertFalse(edge.schedule_edge_refresh())
            bump_content_version()
        th.assert_not_called()

    @override_settings(**ON)
    def test_refresh_calls_nuxt_then_nginx_with_secrets(self):
        calls = []
        def fake(req, timeout=0):
            calls.append((req.get_method(), req.full_url, dict(req.header_items())))
            return _Resp()
        with mock.patch('urllib.request.urlopen', fake):
            out = edge.refresh_edge()
        self.assertEqual(out, {'purge': True, 'refreshed': 2, 'failed': 0})
        self.assertEqual([c[0] for c in calls], ['POST', 'GET', 'GET'])
        self.assertEqual(calls[0][2]['Authorization'], 'Bearer tok-new')      # API_TOKEN ning birinchisi
        self.assertEqual(calls[1][2]['X-cache-refresh'], 'r-secret')

    @override_settings(SITE_URL='https://uzswlu.example.uz', **ON)
    def test_refresh_uses_site_host_so_nginx_cache_key_matches_visitors(self):
        # nginx kaliti $host ni o'z ichiga oladi: «http://nginx/» (Host: nginx) emas, sayt domeni bilan yangilanishi shart
        hosts = []
        def fake(req, timeout=0):
            hosts.append(dict(req.header_items()).get('Host'))
            return _Resp()
        with mock.patch('urllib.request.urlopen', fake):
            edge.refresh_edge()
        self.assertEqual(hosts, [None, 'uzswlu.example.uz', 'uzswlu.example.uz'])   # birinchisi — Nuxt tozalash (POST)

    @override_settings(**ON)
    def test_failure_does_not_raise(self):
        with mock.patch('urllib.request.urlopen', side_effect=OSError('down')):
            out = edge.refresh_edge()
        self.assertEqual(out, {'purge': False, 'refreshed': 0, 'failed': 2})

    @override_settings(**ON)
    def test_burst_of_saves_is_one_refresh(self):
        with mock.patch.object(edge.threading, 'Thread') as th:
            results = [edge.schedule_edge_refresh() for _ in range(5)]
        self.assertEqual(results, [True, False, False, False, False])
        self.assertEqual(th.call_count, 1)

    @override_settings(**ON)
    def test_bump_schedules_refresh(self):
        with mock.patch.object(edge, 'schedule_edge_refresh') as sch:
            bump_content_version()
        sch.assert_called_once()


    @override_settings(**ON)
    def test_hot_pages_from_nuxt_are_refreshed_too(self):
        # Avval faqat bosh sahifalar yangilanardi — yangilik/tadbir/hujjatlar sahifasi ~30 s eski qolardi
        body = b'{"ok":true,"paths":["/","/yangiliklar","/news/abc","/ru/events?page=2","/yangiliklar"]}'
        got = []
        def fake(req, timeout=0):
            got.append((req.get_method(), req.full_url))
            return _Resp(body if req.get_method() == 'POST' else b'')
        with mock.patch('urllib.request.urlopen', fake):
            out = edge.refresh_edge()
        gets = sorted(u for m, u in got if m == 'GET')
        self.assertEqual(gets, ['http://nginx/', 'http://nginx/news/abc', 'http://nginx/ru', 'http://nginx/ru/events?page=2',
                                'http://nginx/yangiliklar'])   # takrorlar bir marta
        self.assertEqual(out['refreshed'], 5)

    def test_hot_paths_only_safe_local_paths(self):
        # Yo'l nginx manzilining oxiriga qo'shiladi: begona hostga burib yuboradigan shakllar tashlanadi
        body = json.dumps({'paths': ['/ok', '//evil.com/x', '@evil.com', '/a@evil.com', 'http://evil.com', '/sp ace', '/x\\y', 5, None, '/ok']}).encode()
        self.assertEqual(edge.hot_paths(body), ['/ok'])
        self.assertEqual(edge.hot_paths(b'not json'), [])
        self.assertEqual(edge.hot_paths(b'{"ok":true}'), [])
        many = ('{"paths":[%s]}' % ','.join(f'"/p{i}"' for i in range(1000))).encode()
        self.assertEqual(len(edge.hot_paths(many)), edge.MAX_HOT)


class EdgeWorkerTests(SimpleTestCase):
    def test_worker_refreshes_twice(self):
        # birinchi yangilash Nuxt keshi tugamasidan olingan bo'lsa ham, ikkinchisi sahifani to'g'rilaydi
        with mock.patch.object(edge.time, 'sleep') as sl, mock.patch.object(edge, 'refresh_edge') as rf:
            edge._worker()
        self.assertEqual(rf.call_count, 2)
        self.assertEqual([c.args[0] for c in sl.call_args_list], [edge.DEBOUNCE_SECONDS, edge.SECOND_PASS_SECONDS])
