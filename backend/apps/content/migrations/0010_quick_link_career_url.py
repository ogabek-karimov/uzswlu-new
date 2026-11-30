"""«Tezkor xizmatlar» → «Karyera markazi» kartasi: sayt ichidagi /career sahifasi yo'q (404) — universitet karyera
markazi saytiga (https://karyera.uzswlu.uz/) yo'naltiriladi. Admin o'zi boshqa havola qo'ygan bo'lsa tegilmaydi."""
from django.db import migrations

OLD = ('/career', '/career/')
NEW = 'https://karyera.uzswlu.uz/'


def forward(apps, schema_editor):
    apps.get_model('content', 'QuickLink').objects.filter(url__in=OLD).update(url=NEW)


def backward(apps, schema_editor):
    apps.get_model('content', 'QuickLink').objects.filter(url=NEW).update(url=OLD[0])


class Migration(migrations.Migration):
    dependencies = [('content', '0009_unit_heads')]
    operations = [migrations.RunPython(forward, backward)]
