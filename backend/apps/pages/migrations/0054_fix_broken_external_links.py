"""Eski saytdan ko'chgan sahifalardagi buzuq tashqi havolalar:
- `http://https://lex.uz/…` (ikki marta protokol — havola ochilmasdi) → `https://lex.uz/…`;
- xitoycha tarjimada `phd.mininnovation.uz` havolasiga gap davomi yopishib qolgan (`…uz网站进行。` — manzil `xn--…` bo'lib buzilgan)
  → havola `http://www.phd.mininnovation.uz/`, matn havoladan tashqarida."""
import re

from django.db import migrations

FIXES = [
    (re.compile(r'(?:https?://)+(https?://)'), r'\1'),
    (re.compile(r'href="https?://www\.phd\.mininnovation\.[^"]*"'), 'href="http://www.phd.mininnovation.uz/"'),
    (re.compile(r'(phd\.mininnovation\.uz)([^<\x00-\x7f][^<]*)</a>'), r'\1</a>\2'),
]


def fix_html(html: str) -> str:
    for pattern, repl in FIXES:
        html = pattern.sub(repl, html)
    return html


def forward(apps, schema_editor):
    Page = apps.get_model('pages', 'Page')
    for page in Page.objects.all().only('pk', 'body'):
        body = page.body or {}
        new = {k: fix_html(v) if isinstance(v, str) else v for k, v in body.items()}
        if new != body:
            Page.objects.filter(pk=page.pk).update(body=new)


class Migration(migrations.Migration):
    dependencies = [('pages', '0053_news_menu_links')]
    operations = [migrations.RunPython(forward, migrations.RunPython.noop)]
