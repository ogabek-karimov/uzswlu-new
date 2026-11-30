"""Eski saytdagi kafedra ma'lumotini HEMIS kafedralariga (nomi bo'yicha) bir marta qo'yadi — `apps/structure/info_seed.py`.

    python manage.py fill_department_info
"""
from django.core.management.base import BaseCommand

from apps.structure.info_seed import fill_departments, fill_faculties


class Command(BaseCommand):
    help = 'Eski saytdagi fakultet/kafedra ma’lumotini bo‘sh bo‘limlarga qo‘yadi (bir martalik)'

    def handle(self, *args, **opts):
        try:
            f, d = fill_faculties(), fill_departments()
        except Exception as exc:  # noqa: BLE001 — start'ni to'xtatmaydi (HEMIS keshi yo'q va h.k.)
            self.stderr.write(f'Kafedra ma’lumoti: o‘tkazib yuborildi ({exc})')
            return
        self.stdout.write(f'Ma’lumot bo‘limlari: {f} fakultet, {d} kafedra to‘ldirildi')
