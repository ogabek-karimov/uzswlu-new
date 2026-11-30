"""Eski saytdagi (uzswlu.uz) fakultet va kafedra ma'lumotlari → qolib bo'limlari (bir martalik, bo'sh joyga).

Fakultet — `seed_data/faculty_sections.json` (manzil bo'yicha, migratsiyada). Kafedra — `seed_data/department_sections.json`:
HEMIS'dagi kafedra nomi bo'yicha topiladi (alifbo va «kafedrasi» so'zidan qat'i nazar), `Department` yozuvi bo'lmasa yaratiladi.
Har kafedra bir marta to'ldiriladi (`info_seeded`): keyin admin o'zgartirsa yoki o'chirsa — qaytadan qo'yilmaydi.
Ishga tushadi: konteyner start'ida (`fill_department_info`), HEMIS sinxronlashidan keyin va tungi vazifada.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

from django.conf import settings

SEED_DIR = Path(settings.BASE_DIR) / 'seed_data'


def fold(name: str) -> str:
    s = (name or '').lower().replace('&#039;', '').replace('&#39;', '')
    for a, b in (('ö', 'o'), ('ğ', 'g'), ('ş', 'sh'), ('ç', 'ch'), ('№', ' '), ('ё', 'е')):
        s = s.replace(a, b)
    s = re.sub(r'[‘’ʻʼ\'`"«»“”.,]', '', s)
    s = re.sub(r'\b(kafedrasi|kafedra|fakulteti)\b', ' ', s)
    return re.sub(r'[^\w]+', ' ', s).strip()


@lru_cache(maxsize=1)
def _departments_seed() -> dict:
    path = SEED_DIR / 'department_sections.json'
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding='utf-8'))
    return {fold(item['name'].get('uz', '')): item for item in data.values() if item.get('name', {}).get('uz')}


def _clean_name(value: str) -> str:
    value = re.sub(r'&#0?39;', '‘', (value or '').strip()).rstrip('.').strip()
    value = re.sub(r'^Краткая история (?:Департамента|кафедры) ', 'Кафедра ', value)
    return re.sub(r'^A brief history of the ', '', value)


def fill_faculties(Faculty=None) -> int:
    """Bo'limlari bo'sh fakultetlarni seed'dan to'ldiradi. Migratsiyada `Faculty` tarixiy model sifatida beriladi."""
    from .info import FACULTY_TEMPLATE, clean_sections
    if Faculty is None:
        from .models import Faculty
    path = SEED_DIR / 'faculty_sections.json'
    if not path.exists():
        return 0
    data = json.loads(path.read_text(encoding='utf-8'))
    n = 0
    for f in Faculty.objects.filter(slug__in=list(data)):
        if f.sections:
            continue
        sections = clean_sections(data[f.slug], FACULTY_TEMPLATE)
        if sections:
            Faculty.objects.filter(pk=f.pk).update(sections=sections)
            n += 1
    return n


def fill_departments(client=None) -> int:
    """HEMIS kafedralarini seed bilan nomi bo'yicha bog'laydi; hali to'ldirilmaganlariga bo'limlar va ru/en nomini qo'yadi."""
    from apps.hemis import get_client

    from .info import DEPARTMENT_TEMPLATE, clean_sections
    from .models import Department, Faculty

    seed = _departments_seed()
    if not seed:
        return 0
    client = client or get_client()
    filled = 0
    for f in Faculty.objects.all():
        h = client.faculty(f.slug) or {}
        for d in h.get('departments') or []:
            name = d.get('name')
            uz = name.get('uz') if isinstance(name, dict) else str(name or '')
            item = seed.get(fold(uz))
            hid = str(d.get('id') or '')
            if not item or not hid:
                continue
            dep, _ = Department.objects.get_or_create(hemis_id=hid, defaults={'faculty_slug': f.slug, 'name': {}})
            if dep.info_seeded:
                continue
            if not dep.sections:
                dep.sections = clean_sections(item.get('sections') or [], DEPARTMENT_TEMPLATE)
            names = dict(dep.name or {})
            for lang in ('ru', 'en'):
                if not names.get(lang) and item['name'].get(lang):
                    names[lang] = _clean_name(item['name'][lang])
            dep.name = names
            dep.faculty_slug = dep.faculty_slug or f.slug
            dep.info_seeded = True
            dep.save()
            filled += 1
    return filled
