"""BRM: «Greenmetrics» va «Greenmetrics 2025» olib tashlandi — uzswlu.uz da bunday bo'lim yo'q (/greenmetrics-2025 → 404),
bizda faqat namunaviy matnli sahifa edi. BRM menyusidagi 2 ta sahifa va «Hisobotlar» ro'yxatidagi 2 ta havola o'chiriladi;
GreenMetric yo'nalishlari kartalari (SI, EC, WS, TR, ED) endi mos BRM maqsad sahifasiga olib boradi (WR → BRM 6 kabi).
"""
from django.db import migrations

GONE = ['/greenmetrics', '/greenmetrics-2025']
CATEGORY_URL = {
    'SI': '/brm-11-barqaror-shahrlar-va-aholi-yahash-joylari',
    'EC': '/brm-7-arzon-va-toza-energiya',
    'WS': '/brm-12-masuliyatli-istemol-va-ishlab-chiqarish',
    'TR': '/brm-13-iqlim-ozgarishga-qarshi-kurashish',
    'ED': '/brm-4-sifatli-talim',
}


def forward(apps, schema_editor):
    Page = apps.get_model('pages', 'Page')
    SdgOverviewReport = apps.get_model('pages', 'SdgOverviewReport')
    SdgCategory = apps.get_model('pages', 'SdgCategory')
    SdgOverviewReport.objects.filter(url__in=GONE).delete()
    for code, url in CATEGORY_URL.items():
        SdgCategory.objects.filter(code=code, url__in=GONE).update(url=url)
    SdgCategory.objects.filter(url__in=GONE).update(url='/brm')
    Page.objects.filter(slug__in=[u.lstrip('/') for u in GONE]).delete()
    Page.objects.filter(url__in=GONE).delete()


class Migration(migrations.Migration):
    dependencies = [('pages', '0055_activity_cards_first')]
    operations = [migrations.RunPython(forward, migrations.RunPython.noop)]
