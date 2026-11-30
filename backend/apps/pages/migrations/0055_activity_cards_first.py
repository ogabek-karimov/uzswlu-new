"""«Faoliyat» menyusidagi sahifalar: kartali blok matn oxiridan boshiga — kartalar sahifa tepasida.

Bazada belgi admin muharriri ko'rinishida: <p>[[kartalar]]</p> / <p>[[kartalar-N]]</p> (saytga <!-- showcase:N --> bo'lib chiqadi).
Faqat belgi matnning eng oxirida turgan bo'lsa ko'chiriladi (admin boshqa joyga qo'ygan bo'lsa tegilmaydi); barcha tillarda.
"""
import re

from django.db import migrations

ACTIVITY = [
    'korrupsiyaga-qarshi-kurashish', 'yashil-universitet', 'madaniy-marifiy-faoliyat', 'universitet-bitiruvchilari-haqida',
    'xalqaro-aloqalar', 'moliyaviy-faoliyat', 'ilmiy-faoliyat', 'oquv-uslubiy-hujjatlar', 'meyoriy-hujjatlar',
    'xalqaro-akkreditatsiya', 'kelajakka-qadam-markazi',
]
MARK = r'<p>\s*\[\[kartalar(?:-\d+)?\]\]\s*</p>|<!-- showcase:\d+ -->'
TRAILING = re.compile(rf'^(?P<text>.*?)(?P<marks>(?:\s*(?:{MARK}))+)\s*$', re.S)


def cards_first(html: str) -> str:
    m = TRAILING.match(html or '')
    if not m or not m.group('text').strip():
        return html
    marks = ''.join(re.findall(MARK, m.group('marks')))
    return marks + m.group('text').strip()


def forward(apps, schema_editor):
    Page = apps.get_model('pages', 'Page')
    for p in Page.objects.filter(slug__in=ACTIVITY):
        body = {k: cards_first(v) if isinstance(v, str) else v for k, v in (p.body or {}).items()}
        if body != p.body:
            Page.objects.filter(pk=p.pk).update(body=body)


class Migration(migrations.Migration):
    dependencies = [('pages', '0054_fix_broken_external_links')]
    operations = [migrations.RunPython(forward, migrations.RunPython.noop)]
