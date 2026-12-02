"""Vaqt kelganda sayt keshi o'zi yangilanadi (apps/content/scheduled.py; run_nightly har ≤15 s chaqiradi).
Avval rejalashtirilgan yangilik nashr vaqtidan keyin ham keshlar muddati tugaguncha (1–1,5 daqiqa) saytda ko'rinmasdi."""
from datetime import timedelta
from unittest import mock

from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from apps.content import scheduled
from apps.content.models import Post


class ScheduledRefreshTests(TestCase):
    def setUp(self):
        cache.clear()
        self.t0 = timezone.now()

    def post(self, **kw):
        base = dict(type='news', title={'uz': 'Rejalashtirilgan'}, slug=f'p{Post.objects.count()}', status='published')
        return Post.objects.create(**{**base, **kw})

    def tick(self, seconds):
        with mock.patch('apps.api.common.bump_content_version') as bump:
            n = scheduled.refresh_if_due(self.t0 + timedelta(seconds=seconds))
        return n, bump.call_count

    def test_scheduled_post_triggers_refresh_once_when_due(self):
        self.post(published_at=self.t0 + timedelta(seconds=20))
        self.assertEqual(self.tick(0), (0, 0))      # birinchi chaqiruv — boshlang'ich nuqta
        self.assertEqual(self.tick(15), (0, 0))     # hali vaqti kelmagan
        self.assertEqual(self.tick(30), (1, 1))     # 20-soniya o'tdi — yangilanadi
        self.assertEqual(self.tick(45), (0, 0))     # takror yangilanmaydi

    def test_draft_hidden_or_deleted_are_ignored(self):
        due = self.t0 + timedelta(seconds=5)
        self.post(published_at=due, status='draft')
        self.post(published_at=due, hidden=True)
        self.post(published_at=due, deleted_at=self.t0)
        self.tick(0)
        self.assertEqual(self.tick(10), (0, 0))

    def test_event_start_and_end_refresh(self):
        self.post(type='events', published_at=self.t0 - timedelta(days=1),
                  starts_at=self.t0 + timedelta(seconds=5), ends_at=self.t0 + timedelta(seconds=25))
        self.tick(0)
        self.assertEqual(self.tick(10)[1], 1)       # boshlandi: «Tez orada» dan chiqadi
        self.assertEqual(self.tick(20)[1], 0)
        self.assertEqual(self.tick(30)[1], 1)       # tugadi

    def test_slide_window(self):
        from apps.content.models import Slide
        from apps.core.models import Media
        img = Media.objects.create(file='x.webp')
        Slide.objects.create(name='Bayram', image=img, starts_at=self.t0 + timedelta(seconds=5))
        self.tick(0)
        self.assertEqual(self.tick(10)[1], 1)

    def test_long_downtime_is_capped(self):
        self.post(published_at=self.t0 - timedelta(days=3))   # 3 kun oldin — allaqachon ko'rinib bo'lgan
        cache.set(scheduled.LAST_KEY, (self.t0 - timedelta(days=5)).timestamp(), None)
        self.assertEqual(self.tick(0), (0, 0))
