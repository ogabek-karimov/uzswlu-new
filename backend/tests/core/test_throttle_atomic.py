"""So'rov cheklovi atomik: bir vaqtda kelgan so'rovlar chegaradan oshib o'tib ketmaydi (apps/core/throttles.py).
Avval DRF'ning «o'qib-qo'shib-yozish» usuli poygaga uchrardi: yuklama sinovida qidiruvda 40 o'rniga 57 ta o'tgan."""
import threading
import time
from types import SimpleNamespace

from django.conf import settings
from django.core.cache import cache
from django.core.cache.backends.locmem import LocMemCache
from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory, SimpleTestCase, override_settings

from apps.core.throttles import ScopedThrottle

class SlowLocMem(LocMemCache):
    """Redis kabi: o'qish/yozish tarmoq orqali ~2 ms (shu oraliqda boshqa oqimlar ham o'qiydi — poyga ko'rinadi).
    `incr` esa Redis INCR kabi atomik (LocMemCache uni qulf ostida bajaradi)."""

    def get(self, *args, **kwargs):
        time.sleep(0.002)
        return super().get(*args, **kwargs)

    def set(self, *args, **kwargs):
        time.sleep(0.002)
        return super().set(*args, **kwargs)


LOCMEM = {'default': {'BACKEND': 'tests.core.test_throttle_atomic.SlowLocMem', 'LOCATION': 'throttle-atomic-test'}}


def rest(rate):
    rf = settings.REST_FRAMEWORK
    return {**rf, 'DEFAULT_THROTTLE_RATES': {**rf['DEFAULT_THROTTLE_RATES'], 'search': rate}}


def req(ip='203.0.113.9'):
    r = RequestFactory().get('/api/search', REMOTE_ADDR=ip)
    r.user = AnonymousUser()
    return r


VIEW = SimpleNamespace(throttle_scope='search', throttle_by_ip=True)


class Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


@override_settings(CACHES=LOCMEM, DEBUG=False, REST_FRAMEWORK=rest('20/min'))
class AtomicThrottleTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def allow(self, clock=None, ip='203.0.113.9'):
        t = ScopedThrottle()
        if clock:
            t.timer = clock
        ok = t.allow_request(req(ip), VIEW)
        return ok, t

    def test_concurrent_requests_never_exceed_limit(self):
        results, start = [], threading.Barrier(60)

        def hit():
            start.wait()                      # 60 oqim bir lahzada
            results.append(self.allow()[0])

        threads = [threading.Thread(target=hit) for _ in range(60)]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        self.assertEqual(results.count(True), 20)

    def test_denied_not_counted_and_retry_after(self):
        clock = Clock(1_000_000 * 60 + 10)   # oynaning 10-soniyasi
        for _ in range(20):
            self.assertTrue(self.allow(clock)[0])
        ok, t = self.allow(clock)
        self.assertFalse(ok)
        self.assertEqual(t.wait(), 50)        # oyna tugashiga 50 s
        for _ in range(30):                   # urinishlar davom etsa ham hisob oshmaydi
            self.allow(clock)
        self.assertEqual(cache.get(f'{t.key}:{int(clock.t // 60)}'), 20)
        self.assertTrue(self.allow(ip='198.51.100.1')[0])   # boshqa tashrifchi — erkin

    def test_sliding_window_blocks_burst_at_boundary(self):
        """Oyna oxirida 20 ta + yangi oyna boshida yana 20 ta — o'tmaydi (oddiy daqiqa hisobida 40 ta o'tardi)."""
        clock = Clock(1_000_000 * 60 + 59)
        for _ in range(20):
            self.assertTrue(self.allow(clock)[0])
        clock.t += 2                          # yangi oynaning 1-soniyasi: oldingi 20 ning ~98% i hali hisobda
        self.assertFalse(self.allow(clock)[0])
        clock.t += 30                         # oyna yarmi: oldingisidan ~10 qoladi → ~10 ta yana o'tadi
        passed = sum(self.allow(clock)[0] for _ in range(20))
        self.assertIn(passed, (9, 10, 11))
        clock.t += 60                         # oldingi oyna butunlay o'tdi
        self.assertTrue(self.allow(clock)[0])
