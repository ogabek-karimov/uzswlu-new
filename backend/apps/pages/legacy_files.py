"""Eski saytdagi (uzswlu.uz) hujjatlarni o'zimizning serverga ko'chirish — admin panel → BRM → «Saytimizga ko'chirish».

BRM hujjatlari bazada avval eski sayt havolasi bilan turadi (url = https://uzswlu.uz/backend/web/…pdf, fayl yo'q) — saytda
darhol ochiladi. Admin tugmani bosganda server fayllarni bittadan yuklab oladi, xavfsizlik tekshiruvidan o'tkazadi
(`filesafe.inspect_bytes`: PDF'da skript/ichki fayl yo'q), `Media` (papka «Hujjatlar») ga saqlaydi va hujjatga biriktiradi.
Faqat uzswlu.uz/backend/web/ dagi PDF'lar olinadi (boshqa manzilga so'rov yuborilmaydi).
"""
import re
import time
import urllib.error
import urllib.parse
import urllib.request

import threading
import uuid

from django.core.cache import cache
from django.core.files.base import ContentFile
from django.db import connection
from django.db.models import Q
from django.utils import timezone

from apps.core import filesafe
from apps.core.models import Media

from .models import SdgGoalReport, SdgOverviewReport

LEGACY_BASE = 'https://uzswlu.uz/backend/web/'
LEGACY_RE = re.compile(r'^https://uzswlu\.uz/backend/web/[^?#]+\.pdf$', re.I)
UA = 'Mozilla/5.0 (compatible; uzswlu-import/1.0)'
MAX_BYTES = 120 * 1024 * 1024
MODELS = (('goal', SdgGoalReport), ('overview', SdgOverviewReport))
PAUSE = 0.5


def legacy_url(fname: str) -> str:
    return f'{LEGACY_BASE}uploads/pagepdf/icon/{urllib.parse.quote(fname)}'


def pending(model):
    """Hali eski saytda turgan (fayli yo'q, havolasi uzswlu.uz/backend/web/…pdf) hujjatlar."""
    return model.objects.filter(file__isnull=True).filter(Q(url__istartswith=LEGACY_BASE)).filter(url__iendswith='.pdf')


def counts() -> dict:
    out = {'total': 0, 'byGoal': {}}
    for r in pending(SdgGoalReport).select_related('goal'):
        out['byGoal'][str(r.goal.n)] = out['byGoal'].get(str(r.goal.n), 0) + 1
        out['total'] += 1
    out['overview'] = pending(SdgOverviewReport).count()
    out['total'] += out['overview']
    return out


def download(url: str, timeout: int = 90) -> bytes:
    if not LEGACY_RE.match(url):
        raise ValueError('faqat uzswlu.uz/backend/web/ dagi PDF')
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 — manzil LEGACY_RE bilan cheklangan
                data = resp.read(MAX_BYTES + 1)
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt == 0:  # eski server ko'p so'rovni cheklaydi — biroz kutib qayta urinish
                time.sleep(3)
                continue
            raise
    if len(data) > MAX_BYTES:
        raise ValueError('fayl 120 MB dan katta')
    if not data.startswith(b'%PDF'):
        raise ValueError('PDF emas')
    filesafe.inspect_bytes(data, '.pdf')
    return data


def import_one(r, prefix: str) -> Media:
    data = download(r.url)
    name = urllib.parse.unquote(r.url.rsplit('/', 1)[-1])
    name = re.sub(r'[^A-Za-z0-9._-]', '_', name)[-80:]
    m = Media(folder='docs', kind='pdf', filesize=len(data), original_size=len(data), alt={}, sizes={})
    m.file.save(f'{prefix}-{name}', ContentFile(data), save=False)
    m.save()
    r.file, r.url = m, ''
    r.save(update_fields=['file', 'url'])
    return m


def error_text(e: Exception) -> str:
    if isinstance(e, urllib.error.HTTPError):
        return {404: 'eski saytda yo‘q (404)', 429: 'eski sayt band (429) — keyinroq qayta urining'}.get(e.code, f'HTTP {e.code}')
    if isinstance(e, (urllib.error.URLError, TimeoutError)):
        return 'eski saytga ulanib bo‘lmadi'
    return str(e) or e.__class__.__name__


# ─── Fon jarayoni ────────────────────────────────────────────────────────────────────────────────────────
# Katta fayllar (80 MB gacha) bitta HTTP so'rov vaqtiga (gunicorn 30 s) sig'maydi — ko'chirish fon oqimida ishlaydi,
# holati umumiy keshda (Redis: barcha gunicorn ishchilari ko'radi). Qulf — bir vaqtda faqat bitta jarayon.
STATE_KEY = 'legacy-files:state'
LOCK_KEY = 'legacy-files:lock'
STOP_KEY = 'legacy-files:stop'
LOCK_SECONDS = 15 * 60  # har fayldan keyin yangilanadi; ishchi to'satdan o'chsa — shuncha vaqtdan keyin qayta boshlash mumkin


def job_state() -> dict:
    return cache.get(STATE_KEY) or {'running': False}


def _save(state: dict) -> None:
    cache.set(STATE_KEY, state, 24 * 3600)


def start_job(by: str = '') -> dict:
    token = uuid.uuid4().hex
    if not cache.add(LOCK_KEY, token, LOCK_SECONDS):
        return job_state()  # allaqachon ishlayapti
    cache.delete(STOP_KEY)
    queue = [(kind, pk) for kind, model in MODELS for pk in pending(model).order_by('pk').values_list('pk', flat=True)]
    state = {'running': True, 'finished': False, 'stopped': False, 'by': by, 'startedAt': timezone.now().isoformat(),
             'total': len(queue), 'left': len(queue), 'done': [], 'failed': [], 'current': None, 'bytes': 0}
    _save(state)
    threading.Thread(target=_worker, args=(token, queue), name='legacy-files', daemon=True).start()
    return state


def stop_job() -> dict:
    cache.set(STOP_KEY, 1, 600)
    return job_state()


def _worker(token: str, queue: list) -> None:
    state = job_state()
    models = dict(MODELS)
    try:
        for kind, pk in queue:
            if cache.get(STOP_KEY):
                state['stopped'] = True
                break
            cache.set(LOCK_KEY, token, LOCK_SECONDS)
            r = pending(models[kind]).filter(pk=pk).select_related(*(['goal'] if kind == 'goal' else [])).first()
            state['left'] -= 1
            if not r:  # bu orada admin olib tashlagan yoki o'zi yuklagan
                continue
            title = (r.title or {}).get('uz') or r.url.rsplit('/', 1)[-1]
            where = f'BRM {r.goal.n}' if kind == 'goal' else 'BRM bosh sahifasi'
            state['current'] = {'title': title, 'where': where}
            _save(state)
            try:
                m = import_one(r, f'brm-{r.goal.n}' if kind == 'goal' else 'brm')
                state['done'].append({'title': title, 'where': where, 'size': m.filesize})
                state['bytes'] += m.filesize or 0
            except Exception as e:  # noqa: BLE001 — har qanday xato ro'yxatga yoziladi, jarayon davom etadi
                state['failed'].append({'title': title, 'where': where, 'error': error_text(e)})
            _save(state)
            time.sleep(PAUSE)  # eski serverni zo'riqtirmaslik uchun
    finally:
        state.update(running=False, finished=not state.get('stopped'), current=None, endedAt=timezone.now().isoformat())
        _save(state)
        if cache.get(LOCK_KEY) == token:
            cache.delete(LOCK_KEY)
        cache.delete(STOP_KEY)
        connection.close()
