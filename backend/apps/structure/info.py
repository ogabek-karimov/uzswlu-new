"""Fakultet va kafedra haqidagi HEMIS'da yo'q ma'lumot — qolib bo'limlari.

Saqlanishi (`Faculty.sections`, `Department.sections`): [{"key": "history", "html": {"uz": "...", "ru": "..."}},
{"key": "custom-1", "title": {"uz": "..."}, "html": {...}}]. Qolib bo'limlari tartibi va nomi shu yerda (bitta manba:
admin ham, sayt ham shundan oladi); admin qolibdan tashqari o'z bo'limini qo'shishi mumkin («custom-N», nomi bilan).
HEMIS'da bor narsalar (rahbar, xodimlar, yo'nalishlar, fanlar, kafedralar) qolibga kirmaydi — ular sahifada o'zi chiqadi.
"""
import re

from apps.core.fields import tr
from apps.core.html import clean_html

LANGS = ('uz', 'ru', 'en', 'zh')


def _t(uz, ru, en, zh):
    return {'uz': uz, 'ru': ru, 'en': en, 'zh': zh}


FACULTY_TEMPLATE = [
    {'key': 'history', 'title': _t('Tarix', 'История', 'History', '历史'),
     'hint': 'Fakultet qaçon va qanday taşkil topgani, muhim bosqiçlar, taniqli olimlar'},
    {'key': 'activity', 'title': _t('Ta’lim va ilmiy faoliyat', 'Учебная и научная деятельность', 'Teaching and research', '教学与科研'),
     'hint': 'Ta’lim jarayoni xususiyatlari, ilmiy maktablar, loyihalar, konferensiyalar'},
    {'key': 'international', 'title': _t('Xalqaro hamkorlik', 'Международное сотрудничество', 'International cooperation', '国际合作'),
     'hint': 'Hamkor universitetlar (davlat bo‘yiça), qöşma dasturlar, almaşinuv'},
    {'key': 'achievements', 'title': _t('Yutuqlar', 'Достижения', 'Achievements', '成就'),
     'hint': 'Talaba va öqituvçilar yutuqlari, stipendiyalar, olimpiadalar, mukofotlar'},
    {'key': 'internship', 'title': _t('Stajirovka va amaliyot', 'Стажировки и практика', 'Internships and practice', '实习与实践'),
     'hint': 'Xorijiy stajirovkalar, malaka oşiriş, amaliyot joylari'},
    {'key': 'facilities', 'title': _t('Moddiy-texnik baza', 'Материально-техническая база', 'Facilities', '物质技术基础'),
     'hint': 'Auditoriyalar, laboratoriyalar, resurs markazlari, jihozlar'},
    {'key': 'admission', 'title': _t('Qabul va öqişga kiriş', 'Поступление', 'Admission', '招生'),
     'hint': 'Öqişga kiriş tartibi, kerakli hujjatlar, maslahatlar (fakultetga xos bölsa)'},
]
DEPARTMENT_TEMPLATE = [
    {'key': 'history', 'title': _t('Kafedra haqida', 'О кафедре', 'About the department', '教研室简介'),
     'hint': 'Taşkil topgan yili, tarixi, kafedrani boşqargan mudirlar, bugungi holati'},
    {'key': 'goals', 'title': _t('Maqsad va vazifalar', 'Цели и задачи', 'Goals and objectives', '目标与任务'),
     'hint': 'Kafedraning asosiy maqsadi va vazifalari (röyxat)'},
    {'key': 'research', 'title': _t('Ilmiy faoliyat', 'Научная деятельность', 'Research', '科研'),
     'hint': 'Ilmiy yönalişi, loyihalar, ilmiy salohiyat, doktorantlar va mustaqil izlanuvçilar'},
    {'key': 'publications', 'title': _t('Öquv-uslubiy işlar va naşrlar', 'Учебно-методическая работа и публикации', 'Teaching materials and publications', '教学方法与出版物'),
     'hint': 'Darsliklar, öquv qöllanmalar, maqolalar, patentlar'},
    {'key': 'partners', 'title': _t('Hamkorlik', 'Сотрудничество', 'Cooperation', '合作'),
     'hint': 'Mahalliy va xalqaro hamkor taşkilotlar, xorijiy mehmonlar'},
    {'key': 'achievements', 'title': _t('Yutuqlar', 'Достижения', 'Achievements', '成就'),
     'hint': 'Öqituvçi va talabalar yutuqlari, olimpiadalar, mukofotlar'},
    {'key': 'events', 'title': _t('Ma’naviy-ma’rifiy işlar va tadbirlar', 'Духовно-просветительская работа и мероприятия', 'Events and outreach', '文化教育与活动'),
     'hint': 'Tadbirlar, seminarlar, konferensiyalar, toğaraklar'},
]
TEMPLATES = {'faculty': FACULTY_TEMPLATE, 'department': DEPARTMENT_TEMPLATE}
CUSTOM = re.compile(r'^custom-\d{1,4}$')
MAX_SECTIONS = 30


def _text(html: str) -> str:
    return re.sub(r'<[^>]+>|&nbsp;|\s', '', html or '')


def clean_sections(value, template: list[dict]) -> list[dict]:
    """Admin/seed'dan kelgan bo'limlarni tekshiradi va tozalaydi: noma'lum kalit, bo'sh matn tashlanadi; HTML — `clean_html`.
    Qolib bo'limlari qolib tartibida, o'zinikilar — kiritilgan tartibda, oxirida."""
    if not isinstance(value, list):
        return []
    keys = [t['key'] for t in template]
    by_key, custom = {}, []
    for raw in value[:MAX_SECTIONS]:
        if not isinstance(raw, dict):
            continue
        key = str(raw.get('key') or '')
        html_in = raw.get('html') if isinstance(raw.get('html'), dict) else {}
        html = {lang: clean_html(str(html_in[lang])) for lang in LANGS if html_in.get(lang) and _text(str(html_in[lang]))}
        html = {k: v for k, v in html.items() if _text(v)}
        if key in keys:
            if html:
                by_key[key] = {'key': key, 'html': html}
        elif CUSTOM.match(key):
            title_in = raw.get('title') if isinstance(raw.get('title'), dict) else {}
            title = {lang: str(title_in[lang]).strip()[:150] for lang in LANGS if str(title_in.get(lang) or '').strip()}
            if title.get('uz') and html and key not in {c['key'] for c in custom}:
                custom.append({'key': key, 'title': title, 'html': html})
    return [by_key[k] for k in keys if k in by_key] + custom


def sections_out(value, kind: str, lang: str) -> list[dict]:
    """Sayt uchun: shu tilda (bo'lmasa o'zbekcha) matni bor bo'limlar — {key, title, html}."""
    titles = {t['key']: t['title'] for t in TEMPLATES[kind]}
    out = []
    for s in value or []:
        html = tr(s.get('html') or {}, lang)
        if not _text(html):
            continue
        title = tr(s.get('title') or titles.get(s.get('key'), {}), lang)
        out.append({'key': s['key'], 'title': title, 'html': html})
    return out


def sections_admin(value, kind: str) -> list[dict]:
    """Admin uchun: qolibning hamma bo'limi (to'ldirilmagani ham, maslahat bilan) + o'z bo'limlari."""
    filled = {s['key']: s for s in value or [] if isinstance(s, dict)}
    out = []
    for t in TEMPLATES[kind]:
        s = filled.get(t['key']) or {}
        out.append({'key': t['key'], 'custom': False, 'title': t['title'], 'hint': t['hint'],
                    'html': {lang: (s.get('html') or {}).get(lang) or None for lang in LANGS}})
    for s in value or []:
        if isinstance(s, dict) and CUSTOM.match(str(s.get('key') or '')):
            out.append({'key': s['key'], 'custom': True, 'title': {lang: (s.get('title') or {}).get(lang) or None for lang in LANGS},
                        'hint': '', 'html': {lang: (s.get('html') or {}).get(lang) or None for lang in LANGS}})
    return out
