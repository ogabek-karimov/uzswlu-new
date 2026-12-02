"""Kontent versiyasi (ochiq API keshi) tranzaksiya tasdiqlangandan keyin ham oshadi (apps/api/common.py: bump_content_version).
Aks holda tranzaksiya ichidagi signal versiyani oshirgan zahoti kelgan so'rov eski ma'lumotni yangi kalit ostida keshlab qo'yardi."""
from django.core.cache import cache
from django.db import transaction
from django.test import TestCase

from apps.api.common import bump_content_version


class ContentVersionTests(TestCase):
    def test_bumps_again_after_commit(self):
        cache.set('content_ver', 10, None)
        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            with transaction.atomic():
                bump_content_version()
                self.assertEqual(cache.get('content_ver'), 11)   # darhol
        self.assertEqual(len(callbacks), 1)
        self.assertEqual(cache.get('content_ver'), 12)           # tasdiqlangach yana bir marta

    def test_cache_failure_does_not_break_save(self):
        from unittest import mock
        with mock.patch('apps.api.common.cache.incr', side_effect=RuntimeError('redis down')):
            bump_content_version()   # xato tashqariga chiqmaydi
