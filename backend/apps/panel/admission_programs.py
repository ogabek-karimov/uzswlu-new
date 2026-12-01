"""Qabul sahifasidagi «O'zingizga mos yo'nalishni toping» ro'yxati: yo'nalishlar HEMIS'dan keladi, admin ulardan saytda
ko'rinadiganlarini tanlaydi (va muddatini to'g'rilaydi — HEMIS'da muddat yo'q).

GET  /api/cms/panel/admission-programs — HEMIS'dagi barcha yo'nalishlar (fakultet bo'yicha) + qaysilari qabul sahifasida;
     `extra` — qabul sahifasida turgan, lekin HEMIS ro'yxatida topilmagan eski (qo'lda kiritilgan) yo'nalishlar.
POST /api/cms/panel/admission-programs {items: [{key, show, years}], extra: [{id, show}]} — tanlovni saqlaydi.

Saqlanganda `Program` yozuvi yaratiladi/yangilanadi: nomi HEMIS'dan (4 tilda), fakulteti, darajasi, shakli; `in_admission`
— tanlov. Sayt (`admission_out`) aynan `Program.in_admission` ni o'qiydi; yil arxivga o'tganda ro'yxat nusxalanadi.
"""
from django.db import transaction
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response

from apps.accounts import roles as rl
from apps.core.activity import log_activity, purge_site_cache
from apps.hemis import get_client
from apps.structure.models import FORM_LABELS, Faculty, Program

from .auth import error
from .views import PanelView

TAG = ['Admin panel: qabul']
LANGS = ('uz', 'ru', 'en', 'zh')
LEVELS = ('bachelor', 'master', 'phd')


def allowed(request) -> bool:
    """Qabul yillarini tahrirlay oladiganlar (superadmin yoki «admission» bo'limida tahrirlash huquqi)."""
    u = request.user
    return bool(u and u.is_authenticated and u.status != 'disabled' and (u.role == 'superadmin' or rl.allows(u, 'admission', 'update')))


def _form_id(x: dict) -> str:
    if x.get('formId') in FORM_LABELS:
        return x['formId']
    label = str(x.get('form') or '')
    return next((k for k, v in FORM_LABELS.items() if label in v.values()), 'day')


def hemis_programs() -> list[dict]:
    """HEMIS'dagi yo'nalishlar: har fakultet bo'yicha, takrorlanmaydi. `key` — fakultet|shifr|daraja|shakl."""
    out, seen = [], set()
    for f in get_client().faculties():
        progs = f.get('programs') or {}
        rows = progs.get('uz') if isinstance(progs, dict) else progs
        for i, x in enumerate(rows or []):
            level = x.get('level') if x.get('level') in LEVELS else 'bachelor'
            form = _form_id(x)
            key = f"{f['slug']}|{x.get('code', '')}|{level}|{form}"
            if key in seen or not x.get('title'):
                continue
            seen.add(key)
            # Nomning tarjimalari — HEMIS nusxasidagi shu tartibdagi yozuv (bo'lmasa — o'zbekcha)
            title = {}
            for lang in LANGS:
                rows_l = progs.get(lang) if isinstance(progs, dict) else None
                y = rows_l[i] if isinstance(rows_l, list) and i < len(rows_l) else None
                title[lang] = (y or {}).get('title') or x['title']
            out.append({
                'key': key, 'facultySlug': f['slug'], 'faculty': (f.get('name') or {}).get('uz', '') if isinstance(f.get('name'), dict) else str(f.get('name') or ''),
                'code': str(x.get('code') or ''), 'title': title, 'level': level, 'formId': form, 'years': x.get('years') or None,
            })
    return out


def _match(item: dict, programs: list[Program], used: set[int]) -> Program | None:
    """Saytdagi shu yo'nalish: avval fakulteti ham mos, keyin fakultetsiz (eski qo'lda kiritilgan) yozuv."""
    same = [p for p in programs if p.pk not in used and p.code == item['code'] and p.level == item['level'] and p.form == item['formId']]
    return next((p for p in same if p.faculty and p.faculty.slug == item['facultySlug']), None) \
        or next((p for p in same if p.faculty is None or not p.faculty.slug), None)


def _state():
    programs = list(Program.objects.select_related('faculty'))
    used: set[int] = set()
    items = []
    for x in hemis_programs():
        p = _match(x, programs, used)
        if p:
            used.add(p.pk)
        items.append({**x, 'title': x['title']['uz'], 'show': bool(p and p.in_admission),
                      'years': (p.years if p else None) or x['years'] or 4})
    extra = [{
        'id': p.pk, 'code': p.code, 'title': (p.title or {}).get('uz', ''), 'level': p.level, 'formId': p.form, 'years': p.years,
        'faculty': (p.faculty.name or {}).get('uz', '') if p.faculty else '', 'show': True,
    } for p in programs if p.in_admission and p.pk not in used]
    return items, extra, programs, used


class AdmissionProgramsView(PanelView):
    @extend_schema(tags=TAG, summary='Qabul sahifasi yo‘nalishlari: HEMIS ro‘yxati va tanlov', responses=OpenApiTypes.OBJECT)
    def get(self, request):
        if not allowed(request):
            return error('Ruxsat yo‘q', 403)
        items, extra, _, _ = _state()
        synced = get_client().synced_at()
        return Response({'syncedAt': synced.isoformat() if synced else None, 'items': items, 'extra': extra})

    @extend_schema(tags=TAG, summary='Qabul sahifasi yo‘nalishlarini saqlash', request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        if not allowed(request):
            return error('Ruxsat yo‘q', 403)
        data = request.data if isinstance(request.data, dict) else {}
        wanted = {str(x.get('key')): x for x in (data.get('items') or []) if isinstance(x, dict) and x.get('key')}
        extra_wanted = {int(x['id']): x for x in (data.get('extra') or []) if isinstance(x, dict) and str(x.get('id', '')).isdigit()}
        faculties = {f.slug: f for f in Faculty.objects.all()}
        programs = list(Program.objects.select_related('faculty'))
        used: set[int] = set()
        with transaction.atomic():
            for order, x in enumerate(hemis_programs(), start=1):
                p = _match(x, programs, used)
                if p:
                    used.add(p.pk)
                w = wanted.get(x['key'])
                if w is None:          # so'rovda yo'q — tegmaymiz
                    continue
                show = bool(w.get('show'))
                if not p and not show:  # saytda yo'q va tanlanmagan — yozuv yaratish shart emas
                    continue
                if not p:
                    p = Program(code=x['code'], level=x['level'], form=x['formId'])
                    programs.append(p)
                try:
                    years = int(w.get('years') or 0)
                except (TypeError, ValueError):
                    years = 0
                p.title = {**(p.title or {}), **x['title']}   # nomi HEMIS'dan (ustuvor)
                p.faculty = faculties.get(x['facultySlug']) or p.faculty
                p.years = years if 1 <= years <= 10 else (p.years or x['years'] or 4)
                p.in_admission = show
                p.order = order
                p.save()
                used.add(p.pk)
            for pk, w in extra_wanted.items():
                p = next((q for q in programs if q.pk == pk and q.pk not in used), None)
                if p and p.in_admission != bool(w.get('show')):
                    p.in_admission = bool(w.get('show'))
                    p.save(update_fields=['in_admission'])
        shown = Program.objects.filter(in_admission=True).count()
        log_activity(request, action='update', entity='admission-years', label=f'Qabul sahifasi yo‘nalishlari yangilandi ({shown} ta)')
        purge_site_cache(('admission', 'home'))
        items, extra, _, _ = _state()
        return Response({'items': items, 'extra': extra, 'message': f'Saqlandi: qabul sahifasida {shown} ta yo‘nalish'})
