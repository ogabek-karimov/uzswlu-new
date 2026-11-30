"""BRM 1–17: hujjatlari umuman yo'q maqsadlarga (PDF fayllar serverga ko'chirilmagan — `files-large/brm` yo'q edi)
`seed_data/brm_goals.json` dagi barcha hujjatlar eski sayt havolasi bilan qo'shiladi (url = https://uzswlu.uz/backend/web/…pdf).
Saytda darhol ochiladi; fayllarning o'zi admin panel → BRM → «Saytimizga ko'chirish» bilan serverga olinadi
(`apps.pages.legacy_files`). Tartib (`order`) `seed_goal_files` bilan bir xil — keyin fayllar bilan seed ishlatilsa ham takrorlanmaydi.
"""
from django.db import migrations

from apps.pages.activity_seed import brm_specs
from apps.pages.legacy_files import legacy_url


def forward(apps, schema_editor):
    SdgGoal = apps.get_model('pages', 'SdgGoal')
    SdgGoalReport = apps.get_model('pages', 'SdgGoalReport')
    for s in brm_specs():
        g = SdgGoal.objects.filter(n=s['n']).first()
        if not g or g.reports.exists():
            continue
        keys = set(g.sections.values_list('key', flat=True))
        items = [(x['key'], d) for x in s['sections'] for d in x['docs']] + [('', d) for d in s.get('docs', [])]
        SdgGoalReport.objects.bulk_create([
            SdgGoalReport(goal=g, file=None, url=legacy_url(fname), title=title, meta={}, display='open', height=680, order=n,
                          section=key if key in keys else '')
            for n, (key, (fname, title)) in enumerate(items, start=1)
        ])


class Migration(migrations.Migration):
    dependencies = [('pages', '0056_remove_greenmetrics_pages')]
    operations = [migrations.RunPython(forward, migrations.RunPython.noop)]
