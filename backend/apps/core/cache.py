"""Redis o'chib qolsa ham backend ishlayveradigan kesh.

Django'ning `RedisCache` i Redis bilan aloqa bo'lmasa har kesh amalida xato tashlaydi — ochiq API, so'rov cheklovi
(throttle), login bloklash hisobi... hammasi 500 qaytarardi, ulanishga urinish esa har so'rovni sekinlashtirardi.

`ResilientRedisCache`:
  - ulanish va javob uchun qisqa vaqt cheklovi (`socket_connect_timeout`, `socket_timeout`, settings.py da);
  - Redis xatosida «uzgich» ochiladi: shundan keyin so'rovlar Redis'ga umuman bormaydi (kutib qolmaydi). Redis qaytdimi —
    har `REDIS_RETRY_SECONDS` da FONDAGI oqim `PING` bilan tekshiradi (Redis manzilini DNS'da qidirish ~4 s olishi mumkin —
    buni hech bir so'rov kutmaydi); javob kelsa uzgich yopiladi;
  - shu vaqtda barcha amallar jarayonning o'z xotirasidagi zaxira keshga (LocMemCache) o'tadi — qulflar (`cache.add`),
    so'rov cheklovi va login bloklash hisoblari ishlashda davom etadi (faqat har gunicorn jarayoni uchun alohida).

`incr` da kalit yo'qligi (ValueError) kabi oddiy kesh xatolari o'z holicha uzatiladi — faqat Redis aloqasi xatolari ushlanadi.
"""
import logging
import threading
import time

from django.core.cache.backends.locmem import LocMemCache
from django.core.cache.backends.redis import RedisCache
from redis.backoff import NoBackoff
from redis.exceptions import RedisError
from redis.retry import Retry

logger = logging.getLogger('uzswlu.cache')

REDIS_RETRY_SECONDS = 15
_ERRORS = (RedisError, OSError)
# Uzgich holati jarayon bo'yicha umumiy (Redis manzili bo'yicha): Django har oqim/so'rov konteksti uchun kesh obyektini
# alohida yaratadi — holat obyekt ichida bo'lsa har yangi obyekt Redis'ni qaytadan urib, DNS/ulanishni kutardi (~4 s)
_LOCK = threading.Lock()
_DOWN: set[str] = set()              # uzgich ochiq (Redis ishlamayapti)
_NEXT_PROBE: dict[str, float] = {}   # keyingi fon tekshiruvi vaqti
_PROBING: set[str] = set()           # hozir fonda tekshirilmoqda


def reset_breakers() -> None:
    """Sinovlar uchun: barcha uzgichlarni yopish."""
    with _LOCK:
        _DOWN.clear(); _NEXT_PROBE.clear(); _PROBING.clear()


class ResilientRedisCache(RedisCache):
    def __init__(self, server, params):
        # redis-py 6 ulanish xatosida standart bo'yicha 3 marta qayta urinadi — Redis manzilini DNS'da qidirish ~4 s bo'lsa,
        # bitta kesh amali ~16 s kutardi. Qayta urinish yo'q: xato bo'lsa darhol zaxira keshga o'tamiz.
        params = {**params, 'OPTIONS': {'retry': Retry(NoBackoff(), 0), **params.get('OPTIONS', {})}}
        super().__init__(server, params)
        # LocMemCache ma'lumoti nomi bo'yicha jarayonda umumiy — barcha obyektlar bitta zaxira keshni ko'radi
        self._fallback = LocMemCache('redis-fallback', {'TIMEOUT': params.get('TIMEOUT', 300), 'OPTIONS': {'MAX_ENTRIES': 5000}})
        self._breaker_key = str(server)

    @property
    def redis_down(self) -> bool:
        return self._breaker_key in _DOWN

    def _trip(self, error) -> None:
        with _LOCK:
            first = self._breaker_key not in _DOWN
            _DOWN.add(self._breaker_key)
            _NEXT_PROBE[self._breaker_key] = time.monotonic() + REDIS_RETRY_SECONDS
        if first:
            logger.warning('Redis bilan aloqa yo‘q (%s) — zaxira kesh (jarayon xotirasi) ishlatiladi, Redis fonda har %s s tekshiriladi',
                           error.__class__.__name__, REDIS_RETRY_SECONDS)

    def _maybe_probe(self) -> None:
        key = self._breaker_key
        with _LOCK:
            if key in _PROBING or time.monotonic() < _NEXT_PROBE.get(key, 0.0):
                return
            _PROBING.add(key)
            _NEXT_PROBE[key] = time.monotonic() + REDIS_RETRY_SECONDS
        threading.Thread(target=self._probe, name='redis-probe', daemon=True).start()

    def _probe(self) -> None:
        key = self._breaker_key
        try:
            self._cache.get_client(write=True).ping()
        except _ERRORS:
            pass
        else:
            with _LOCK:
                _DOWN.discard(key)
            logger.warning('Redis qaytdi — kesh yana Redis’da')
        finally:
            with _LOCK:
                _PROBING.discard(key)

    def _call(self, name, *args, **kwargs):
        if self.redis_down:
            self._maybe_probe()
            return getattr(self._fallback, name)(*args, **kwargs)
        try:
            return getattr(super(), name)(*args, **kwargs)
        except _ERRORS as error:
            self._trip(error)
            return getattr(self._fallback, name)(*args, **kwargs)

    def add(self, *args, **kwargs):
        return self._call('add', *args, **kwargs)

    def get(self, *args, **kwargs):
        return self._call('get', *args, **kwargs)

    def set(self, *args, **kwargs):
        return self._call('set', *args, **kwargs)

    def touch(self, *args, **kwargs):
        return self._call('touch', *args, **kwargs)

    def delete(self, *args, **kwargs):
        return self._call('delete', *args, **kwargs)

    def get_many(self, *args, **kwargs):
        return self._call('get_many', *args, **kwargs)

    def has_key(self, *args, **kwargs):
        return self._call('has_key', *args, **kwargs)

    def incr(self, *args, **kwargs):
        return self._call('incr', *args, **kwargs)

    def set_many(self, *args, **kwargs):
        return self._call('set_many', *args, **kwargs)

    def delete_many(self, *args, **kwargs):
        return self._call('delete_many', *args, **kwargs)

    def clear(self):
        self._fallback.clear()
        return self._call('clear')
