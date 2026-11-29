"""Redis o'chganda backend keshi (apps/core/cache.py): xato tashlamaydi, zaxira keshga o'tadi, Redis'ni so'rov ichida qayta urmaydi."""
import time
from unittest import mock

from django.core.cache.backends.redis import RedisCache
from django.test import SimpleTestCase

from apps.core import cache as cache_mod
from apps.core.cache import ResilientRedisCache, reset_breakers

# Hech kim tinglamaydigan port — ulanish darhol rad etiladi
DEAD = 'redis://127.0.0.1:1/0'
OPTS = {'OPTIONS': {'socket_connect_timeout': 0.5, 'socket_timeout': 0.5}}


def make():
    reset_breakers()   # har test toza holatdan
    return ResilientRedisCache(DEAD, OPTS)


def wait_probe(c, limit=5.0):
    end = time.monotonic() + limit
    while c._breaker_key in cache_mod._PROBING and time.monotonic() < end:
        time.sleep(0.02)


class ResilientRedisCacheTests(SimpleTestCase):
    def setUp(self):
        logger = cache_mod.logger
        self._level = logger.level
        logger.setLevel('ERROR')   # sinovda ogohlantirishlar chiqmasin

    def tearDown(self):
        cache_mod.logger.setLevel(self._level)
        reset_breakers()

    def test_operations_do_not_raise_when_redis_is_down(self):
        c = make()
        self.assertIsNone(c.get('x'))
        self.assertTrue(c.redis_down)
        c.set('a', 1)
        self.assertEqual(c.get('a'), 1)
        self.assertEqual(c.get_or_set('b', 7), 7)
        self.assertEqual(c.get_many(['a', 'b']), {'a': 1, 'b': 7})
        c.delete('a')
        self.assertIsNone(c.get('a'))

    def test_locks_and_counters_keep_working(self):
        c = make()
        self.assertTrue(c.add('lock', 1, 10))    # birinchi — qulfni oldi
        self.assertFalse(c.add('lock', 1, 10))   # ikkinchisi — band (to'dan himoya va takror yuborish cheklovi saqlanadi)
        c.add('fails', 0, 60)
        self.assertEqual(c.incr('fails'), 1)
        self.assertEqual(c.incr('fails'), 2)

    def test_incr_missing_key_still_raises_value_error(self):
        c = make()
        c.get('warm')  # uzgichni ochish
        with self.assertRaises(ValueError):      # bump_content_version shunga tayanadi
            c.incr('content_ver')

    def test_requests_never_hit_redis_while_down(self):
        c = make()
        calls = []
        real_get = RedisCache.get
        with mock.patch.object(RedisCache, 'get', lambda self, *a, **k: calls.append(1) or real_get(self, *a, **k)):
            c.get('k')                           # Redis'ga urinish — xato, uzgich ochiladi
            for _ in range(20):
                c.get('k')
            future = time.monotonic() + cache_mod.REDIS_RETRY_SECONDS + 1
            with mock.patch.object(cache_mod.time, 'monotonic', return_value=future):
                c.get('k')                       # tekshiruv vaqti keldi — lekin so'rov o'zi Redis'ga bormaydi (fonda PING)
            wait_probe(c)
        self.assertEqual(len(calls), 1)
        self.assertTrue(c.redis_down)            # o'lik port — tekshiruv muvaffaqiyatsiz, uzgich ochiq qoladi

    def test_slow_probe_does_not_block_requests(self):
        c = make()
        c.get('k')
        slow = mock.MagicMock()
        slow.ping.side_effect = lambda: time.sleep(1.5)   # Redis manzili DNS'da sekin qidirilgandek
        future = time.monotonic() + cache_mod.REDIS_RETRY_SECONDS + 1
        with mock.patch.object(c._cache, 'get_client', return_value=slow), \
                mock.patch.object(cache_mod.time, 'monotonic', return_value=future):
            start = time.perf_counter()
            for _ in range(50):
                c.get('k')
            self.assertLess(time.perf_counter() - start, 0.3)
            self.assertEqual(slow.ping.call_count, 1)    # bitta fon tekshiruvi, takrorlanmaydi
        wait_probe(c)

    def test_successful_probe_closes_breaker(self):
        c = make()
        c.get('k')
        ok = mock.MagicMock()
        future = time.monotonic() + cache_mod.REDIS_RETRY_SECONDS + 1
        with mock.patch.object(c._cache, 'get_client', return_value=ok), \
                mock.patch.object(cache_mod.time, 'monotonic', return_value=future):
            c.get('k')
            wait_probe(c)
        self.assertFalse(c.redis_down)

    def test_breaker_shared_between_instances(self):
        # Django har oqim uchun yangi kesh obyekti yaratadi — uzgich ochilgani hammasiga ko'rinishi kerak
        a = make()
        a.get('k')
        calls = []
        real_get = RedisCache.get
        with mock.patch.object(RedisCache, 'get', lambda self, *x, **k: calls.append(1) or real_get(self, *x, **k)):
            b = ResilientRedisCache(DEAD, OPTS)
            self.assertTrue(b.redis_down)
            b.get('k')
        self.assertEqual(calls, [])
        a.set('shared', 5)
        self.assertEqual(b.get('shared'), 5)     # zaxira kesh ham umumiy

    def test_redis_client_does_not_retry(self):
        # redis-py 6 standart bo'yicha 3 marta qayta urinadi (DNS sekin bo'lsa ~16 s) — o'chirilgan bo'lishi kerak
        c = make()
        pool = c._cache._get_connection_pool(write=True)
        self.assertEqual(pool.connection_kwargs['retry']._retries, 0)

    def test_fast_when_down(self):
        c = make()
        c.get('k')
        start = time.monotonic()
        for i in range(200):
            c.get(f'k{i}')
            c.add(f'l{i}', 1, 5)
        self.assertLess(time.monotonic() - start, 0.5)
