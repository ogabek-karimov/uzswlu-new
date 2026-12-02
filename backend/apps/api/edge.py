"""Kontent o'zgarganda sayt qatlamlari keshini darrov yangilash (Nuxt + nginx).

Backend keshi `content_ver` bilan zumda eskiradi. Lekin oldindagi qatlamlar o'z muddati (Nuxt 5 daqiqagacha, nginx 30–60 s)
tugamaguncha eski sahifani berardi. Shuning uchun `bump_content_version()` dan keyin fonda:
  1. Nuxt'ning ichki keshi tozalanadi (`POST EDGE_PURGE_URL`, `Authorization: Bearer <API_TOKEN>`);
  2. nginx orqali bosh sahifalar VA Nuxt aytgan «issiq» sahifalar (so'nggi 11 daqiqada ochilgan — demak nginx keshida
     turganlar: yangilik, tadbir, hujjatlar, aloqa...; frontend/server/utils/hot-pages.ts) `X-Cache-Refresh: <EDGE_REFRESH_TOKEN>`
     sarlavhasi bilan so'raladi — nginx keshni chetlab o'tib yangi nusxani saqlaydi (ochiq nginx'da `purge` yo'q).
     Avval faqat bosh sahifalar yangilanardi: boshqa sahifalarda o'zgarish ~30 s kechikardi (o'lchangan 2026-12-02).
Hammasi ixtiyoriy: sozlama bo'sh bo'lsa hech narsa qilinmaydi. Xato bo'lsa saqlash to'xtamaydi — TTL baribir yangilaydi.
Ketma-ket ko'p saqlash (masalan 20 ta rasm) bitta yangilanishga birlashtiriladi. Yangilash 2 marta bajariladi (+1,5 s va +8,5 s): Nuxt keshi tozalanmay qolsa ham sahifa nginx'da eski qolmaydi.
"""
import json
import logging
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

from django.conf import settings
from django.core.cache import cache

log = logging.getLogger(__name__)

DEBOUNCE_SECONDS = 1.5   # shu oraliqdagi barcha o'zgarishlar bitta yangilanish bo'ladi
TIMEOUT = 5
PAGE_TIMEOUT = 20       # sahifa yangilash (fonda): kesh tozalangach birinchi render «sovuq» — 5 s yetmasdi (o'lchangan: uzilsa nginx ham yangi nusxani saqlamaydi)
MAX_HOT = 400            # Nuxt'dan olingan sahifalar — eng ko'pi (frontend ham shuncha bilan cheklaydi)
PARALLEL = 4             # nginx/Node'ga bir vaqtda shuncha so'rov (sayt tashrifchilariga sezilmasin)


def edge_enabled() -> bool:
    return bool(settings.EDGE_PURGE_URL or (settings.EDGE_REFRESH_URLS and settings.EDGE_REFRESH_TOKEN))


def _first_token() -> str:
    return next((t.strip() for t in (settings.API_TOKEN or '').split(',') if t.strip()), '')


def _request(url: str, method: str, headers: dict, read: bool = False, timeout: float = TIMEOUT) -> bytes:
    req = urllib.request.Request(url, method=method, headers=headers, data=b'' if method == 'POST' else None)
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 — manzillar .env dan (ishonchli)
        return resp.read(2_000_000) if read else resp.read(1)


UNSAFE = frozenset(' @\\\t\r\n')


def hot_paths(body: bytes) -> list[str]:
    """Nuxt javobidagi sahifa yo'llari — faqat xavfsizlari: `/` bilan boshlanadi (`//`, `@`, bo'sh joysiz), shunda manzil
    doim nginx'ning o'ziga boradi (begona hostga so'rov ketmaydi)."""
    try:
        paths = json.loads(body or b'{}').get('paths') or []
    except (ValueError, AttributeError):
        return []
    ok = [p for p in paths if isinstance(p, str) and p.startswith('/') and not p.startswith('//') and len(p) <= 300
          and not any(ch in p for ch in UNSAFE)]
    return list(dict.fromkeys(ok))[:MAX_HOT]


def refresh_edge() -> dict:
    """Nuxt keshini tozalaydi, so'ng nginx'dagi sahifalarni yangilaydi. Natija: {'purge': bool|None, 'refreshed': n}."""
    out = {'purge': None, 'refreshed': 0, 'failed': 0}
    paths: list[str] = []
    if settings.EDGE_PURGE_URL:
        for attempt in (1, 2):   # frontend shu paytda qayta ishga tushayotgan bo'lsa — bir marta qayta uriniladi
            try:
                paths = hot_paths(_request(settings.EDGE_PURGE_URL, 'POST', {'Authorization': f'Bearer {_first_token()}'}, read=True))
                out['purge'] = True
                break
            except Exception as exc:  # noqa: BLE001
                out['purge'] = False
                log.warning('Nuxt keshini tozalab bo‘lmadi (urinish %s/2): %s', attempt, exc)
                if attempt == 1:
                    time.sleep(1.0)
    if settings.EDGE_REFRESH_URLS and settings.EDGE_REFRESH_TOKEN:
        # nginx keshi kaliti `$scheme$host$request_uri`: ichki so'rov (`http://nginx/`) Host'i `nginx` bo'lsa, YANGILANGAN nusxa
        # boshqa kalitga yoziladi, haqiqiy mehmonlarga esa eski nusxa (30 s + «yangilanguncha eskisi») berilaveradi. Shuning uchun
        # sayt domeni Host sifatida yuboriladi.
        host = urlparse(settings.SITE_URL).hostname
        headers = {'X-Cache-Refresh': settings.EDGE_REFRESH_TOKEN}
        if host:
            headers['Host'] = host
        first = urlparse(settings.EDGE_REFRESH_URLS[0])
        base = f'{first.scheme}://{first.netloc}'
        urls = list(dict.fromkeys([*settings.EDGE_REFRESH_URLS, *(base + p for p in paths)]))

        def one(url: str) -> bool:
            try:
                _request(url, 'GET', headers, timeout=PAGE_TIMEOUT)
                return True
            except urllib.error.HTTPError as exc:
                if exc.code in (404, 410):   # sahifa o'chirilgan/yashirilgan — kutilgan holat (ro'yxatdan 11 daqiqada o'zi chiqadi)
                    log.info('Sahifa endi yo‘q (%s): %s', exc.code, url)
                else:
                    log.warning('nginx sahifasini yangilab bo‘lmadi (%s): %s', url, exc)
                return False
            except Exception as exc:  # noqa: BLE001
                log.warning('nginx sahifasini yangilab bo‘lmadi (%s): %s', url, exc)
                return False

        with ThreadPoolExecutor(max_workers=PARALLEL, thread_name_prefix='edge-page') as pool:
            results = list(pool.map(one, urls))
        out['refreshed'] = sum(results)
        out['failed'] = len(results) - out['refreshed']
    log.info('Sayt keshi yangilandi: %s', out)
    return out


SECOND_PASS_SECONDS = 7   # ikkinchi yangilash: birinchisi Nuxt'ning qisqa keshi tugamasidan olingan bo'lsa ham, sahifa nginx'da eski qolmasin


def _worker() -> None:
    try:
        time.sleep(DEBOUNCE_SECONDS)
        refresh_edge()
        time.sleep(SECOND_PASS_SECONDS)
        refresh_edge()
    except RuntimeError:   # jarayon to'xtayapti (gunicorn ishchisi qayta ishga tushdi) — yangilash TTL bilan baribir bo'ladi
        log.info('Sayt keshini yangilash to‘xtatildi: jarayon yopilmoqda')


def schedule_edge_refresh() -> bool:
    """Fon oqimida yangilashni rejalashtiradi. Qaytadi: rejalashtirildimi (o'chiq yoki allaqachon rejalangan bo'lsa — False)."""
    if not edge_enabled():
        return False
    try:
        if not cache.add('edge_refresh_pending', 1, DEBOUNCE_SECONDS):
            return False   # shu oynada allaqachon rejalangan — o'zgarish unda hisobga olinadi
    except Exception:  # noqa: BLE001 — kesh o'chiq bo'lsa ham yangilashga urinamiz
        pass
    threading.Thread(target=_worker, name='edge-refresh', daemon=True).start()
    return True
