"""BRM: eski saytdagi hujjatlarni admin panel orqali serverga ko'chirish (`apps.pages.legacy_files`, /api/cms/panel/legacy-files)."""
import io
import shutil
import tempfile
import urllib.error
from unittest import mock

from django.core.cache import cache
from django.test import override_settings

from apps.accounts.models import Role, User
from apps.pages.legacy_files import LOCK_KEY, STATE_KEY, STOP_KEY, legacy_url
from apps.pages.models import SdgGoal, SdgGoalReport
from tests.panel.test_collections import PanelBase

PDF = b'%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\ntrailer << /Root 1 0 R >>\n%%EOF\n'
URL = '/api/cms/panel/legacy-files'


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def fake_urlopen(req, timeout=0):
    url = req.full_url
    if url.endswith('yoq.pdf'):
        raise urllib.error.HTTPError(url, 404, 'Not Found', {}, None)
    if url.endswith('html.pdf'):
        return FakeResp(b'<html>xato</html>')
    return FakeResp(PDF)


class InlineThread:
    """Testda fon oqimi o'rniga — shu oqimda darhol bajariladi (test bazasi tranzaksiyasini ko'rishi uchun)."""

    def __init__(self, target, args=(), **kw):
        self.target, self.args = target, args

    def start(self):
        with mock.patch('apps.pages.legacy_files.connection'):
            self.target(*self.args)


class LegacyFilesTests(PanelBase):
    def setUp(self):
        super().setUp()
        for k in (LOCK_KEY, STATE_KEY, STOP_KEY):
            cache.delete(k)
            self.addCleanup(cache.delete, k)
        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        override = override_settings(MEDIA_ROOT=self.media)
        override.enable()
        self.addCleanup(override.disable)
        self.goal = SdgGoal.objects.order_by('n').first() or SdgGoal.objects.create(n=1, title={'uz': 'BRM 1'}, url='/brm-1')
        self.goal.reports.all().delete()
        self.ok = SdgGoalReport.objects.create(goal=self.goal, url=legacy_url('111.pdf'), title={'uz': 'Siyosat'}, order=1)
        self.gone = SdgGoalReport.objects.create(goal=self.goal, url=legacy_url('yoq.pdf'), title={'uz': 'Yo‘q fayl'}, order=2)
        self.html = SdgGoalReport.objects.create(goal=self.goal, url=legacy_url('html.pdf'), title={'uz': 'HTML'}, order=3)
        self.other = SdgGoalReport.objects.create(goal=self.goal, url='https://example.com/a.pdf', title={'uz': 'Boshqa sayt'}, order=4)

    def test_counts_only_legacy_links_without_file(self):
        r = self.client.get(URL)
        self.assertEqual(r.status_code, 200)
        body = self.j(r)
        self.assertEqual(body['byGoal'][str(self.goal.n)], 3)  # boshqa saytdagi havola sanalmaydi

    @mock.patch('apps.pages.legacy_files.PAUSE', 0)
    @mock.patch('apps.pages.legacy_files.threading.Thread', InlineThread)
    @mock.patch('apps.pages.legacy_files.urllib.request.urlopen', side_effect=fake_urlopen)
    def test_job_imports_legacy_pdfs_and_reports_failures(self, urlopen):
        r = self.send('post', URL, {'action': 'start'})
        self.assertEqual(r.status_code, 200, r.content[:200])
        job = self.j(self.client.get(URL))['job']
        self.assertFalse(job['running'])
        self.assertTrue(job['finished'])
        self.assertEqual([d['title'] for d in job['done']], ['Siyosat'])
        self.assertEqual({f['title']: f['error'] for f in job['failed']}, {'Yo‘q fayl': 'eski saytda yo‘q (404)', 'HTML': 'PDF emas'})
        self.assertEqual(job['left'], 0)
        self.ok.refresh_from_db()
        self.assertIsNotNone(self.ok.file_id)
        self.assertEqual(self.ok.url, '')
        self.assertEqual(self.ok.file.kind, 'pdf')
        self.gone.refresh_from_db()
        self.assertEqual(self.gone.url, legacy_url('yoq.pdf'))  # xato bo'lgani joyida qoladi (havola ishlashda davom etadi)
        self.other.refresh_from_db()
        self.assertIsNone(self.other.file_id)
        requested = [c.args[0].full_url for c in urlopen.call_args_list]
        self.assertTrue(all(u.startswith('https://uzswlu.uz/backend/web/') for u in requested))
        self.assertIsNone(cache.get(LOCK_KEY))  # qulf bo'shatildi — qayta boshlash mumkin

    def test_second_start_while_running_does_not_spawn(self):
        cache.add(LOCK_KEY, 'boshqa', 60)
        with mock.patch('apps.pages.legacy_files.threading.Thread') as th:
            self.assertEqual(self.send('post', URL, {'action': 'start'}).status_code, 200)
            th.assert_not_called()

    def test_bad_action(self):
        self.assertEqual(self.send('post', URL, {}).status_code, 400)

    def test_editor_without_sdg_rights_is_forbidden(self):
        Role.objects.create(slug='yangilikchi', name='Yangilikchi', permissions={'news': ['read', 'update']})
        u = User(username='leg1', name='Leg', role='yangilikchi', status='active')
        u.set_password('Parol-12345!')
        u.save()
        self.client.logout()
        self.client.force_login(u)
        self.assertEqual(self.client.get(URL).status_code, 403)
        self.assertEqual(self.send('post', URL, {'action': 'start'}).status_code, 403)
