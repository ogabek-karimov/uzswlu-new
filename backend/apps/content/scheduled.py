"""Vaqt kelganda saytni yangilash: rejalashtirilgan post nashr vaqti, tadbirning boshlanishi/tugashi, karusel slaydining
ko'rsatilish boshlanishi/tugashi.

Bu paytda hech kim «Saqlash» ni bosmaydi, shuning uchun kesh versiyasi o'zi oshmasdi: rejalashtirilgan yangilik saytda
keshlar muddati tugaguncha (1–1,5 daqiqa) ko'rinmay turardi, tadbir esa «Tez orada» ro'yxatida qolib ketardi.
`run_nightly` jarayoni har ≤15 s da `refresh_if_due()` ni chaqiradi: oxirgi tekshiruvdan beri shunday vaqt o'tgan bo'lsa —
`bump_content_version()` (ochiq API keshi + Nuxt + nginx'dagi ochilgan sahifalar yangilanadi).
"""
import logging
from datetime import datetime, timedelta, timezone as dt_timezone

from django.core.cache import cache
from django.db.models import Q
from django.utils import timezone

from .models import Post, Slide

log = logging.getLogger(__name__)

LAST_KEY = 'scheduled_check_at'
MAX_GAP_SECONDS = 24 * 3600   # jarayon uzoq to'xtab qolgan bo'lsa ham bir kunlikdan ko'pini qidirmaymiz


def due_posts(since: datetime, now: datetime) -> int:
    """`since` dan `now` gacha vaqti kelgan saytdagi yozuvlar soni (post nashri, tadbir boshlanishi/tugashi, slayd oynasi)."""
    live = Post.objects.filter(status='published', hidden=False, deleted_at__isnull=True)
    posts = live.filter(
        Q(published_at__gt=since, published_at__lte=now)
        | Q(type='events', starts_at__gt=since, starts_at__lte=now)
        | Q(type='events', ends_at__gt=since, ends_at__lte=now),
    ).count()
    slides = Slide.objects.filter(Q(starts_at__gt=since, starts_at__lte=now) | Q(ends_at__gt=since, ends_at__lte=now)).count()
    return posts + slides


def refresh_if_due(now: datetime | None = None) -> int:
    """Vaqti kelgan post bo'lsa — sayt keshini yangilaydi. Qaytadi: shunday postlar soni (0 — hech narsa qilinmadi)."""
    from apps.api.common import bump_content_version

    now = now or timezone.now()
    try:
        last = cache.get(LAST_KEY)
        cache.set(LAST_KEY, now.timestamp(), None)
    except Exception:  # noqa: BLE001 — kesh ishlamasa: keyingi safar
        return 0
    if last is None:
        return 0   # birinchi ishga tushish: avvalgilari allaqachon keshlar muddati bilan yangilangan
    since = max(datetime.fromtimestamp(float(last), tz=dt_timezone.utc), now - timedelta(seconds=MAX_GAP_SECONDS))
    if since >= now:
        return 0
    n = due_posts(since, now)
    if n:
        log.info('Vaqti kelgan postlar: %s — sayt keshi yangilanmoqda', n)
        bump_content_version()
    return n
