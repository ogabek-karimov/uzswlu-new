"""So'rov cheklovlari (rate limit) — tizimga yuklama tushmasligi va parol terib ko'rishdan himoya.

Hisob: kirgan foydalanuvchi bo'lsa — uning id'si, bo'lmasa — haqiqiy IP (NUM_PROXIES hisobga olinadi,
shuning uchun `X-Forwarded-For` ni soxtalashtirib chetlab o'tib bo'lmaydi).
Hisoblagich keshda (CACHES) saqlanadi: bir nechta gunicorn jarayoni orasida umumiy.

Hisoblash — ATOMIK (Redis `INCR`), «sirpanuvchi oyna» bo'yicha: joriy oyna hisobi + oldingi oyna hisobining hali
o'tmagan ulushi. DRF'ning standart usuli (ro'yxatni o'qib, yozuv qo'shib, qayta yozish) bir vaqtdagi so'rovlarda
poygaga uchrardi: 9 jarayon × 4 oqimda bir nechta so'rov bir xil eski ro'yxatni o'qib, hammasi o'tib ketardi
(yuklama sinovi 2026-12-02: qidiruvda 40 o'rniga 57 ta o'tdi). Rad etilgan so'rov hisobga qo'shilmaydi (DRF kabi).
"""
import math
import time

from django.core.cache import cache as default_cache
from rest_framework.throttling import ScopedRateThrottle


# Ishlab chiqish (DEBUG) rejimida umumiy chegaralar o'chadi (bitta kompyuterdan ko'p so'rov normal); kirish va murojaat cheklovlari qoladi
DEV_EXEMPT = frozenset({'public', 'open', 'search', 'panel-read', 'panel-write', 'cabinet', 'docs'})


class ScopedThrottle(ScopedRateThrottle):
    """`view.throttle_scope` (yoki `view.get_throttle_scope(request)`) bo'yicha cheklaydi.

    Sayt serveri (Nuxt) to'g'ri `API_TOKEN` bilan murojaat qilsa — u ishonchli, tashrifchilarning
    hammasi bitta IP'dan ko'rinadi, shuning uchun `public` chegarasi unga qo'llanmaydi.
    """

    cache = default_cache
    timer = time.time

    def allow_request(self, request, view):
        scope = view.get_throttle_scope(request) if hasattr(view, 'get_throttle_scope') else getattr(view, 'throttle_scope', None)
        if not scope:
            return True
        if scope == 'public' and getattr(request, '_api_token_ok', False):
            return True
        from django.conf import settings
        if settings.DEBUG and scope in DEV_EXEMPT:
            return True
        self.scope = scope
        self.rate = self.get_rate()
        self.num_requests, self.duration = self.parse_rate(self.rate)
        if self.rate is None:
            return True
        self.key = self.get_cache_key(request, view)
        if self.key is None:
            return True
        return self._take()

    def _take(self) -> bool:
        """Atomik: joriy oyna hisoblagichini +1 qiladi; chegaradan oshsa qaytarib -1 qiladi va rad etadi."""
        now = self.timer()
        window = self.duration
        slot = int(now // window)
        cur, prev = f'{self.key}:{slot}', f'{self.key}:{slot - 1}'
        self.cache.add(cur, 0, window * 2)          # oyna boshida yaratiladi (bor bo'lsa — tegmaydi)
        try:
            count = self.cache.incr(cur)
        except ValueError:                           # kalit shu orada o'chib ketgan (kesh siqib chiqardi) — qayta boshlaymiz
            self.cache.set(cur, 1, window * 2)
            count = 1
        passed = (now - slot * window) / window      # joriy oynaning qancha qismi o'tdi (0..1)
        estimate = count + (self.cache.get(prev, 0) or 0) * (1 - passed)
        if estimate <= self.num_requests:
            return True
        try:
            self.cache.decr(cur)                     # rad etilgan so'rov hisobga kirmaydi
        except ValueError:
            pass
        self._retry = max(1, math.ceil(window - (now - slot * window)))
        return False

    def wait(self):
        """`Retry-After`: joriy oyna tugashigacha (soniya)."""
        return getattr(self, '_retry', None)

    def get_rate(self):
        from django.conf import settings
        return settings.REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'].get(self.scope)

    def get_cache_key(self, request, view):
        if getattr(view, 'throttle_by_ip', False):
            return self.cache_format % {'scope': self.scope, 'ident': self.get_ident(request)}
        return super().get_cache_key(request, view)
