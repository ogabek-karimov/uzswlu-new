"""«Vakansiya» sahifasi: quruq «Işga joylaşiş böyiça foydali havolalar:» o'rniga sarlavha va qisqa tushuntirish (4 tilda).

Faqat matn hali eski (seed'dagi) holatda bo'lsa almashtiriladi — admin o'zgartirgan tilga tegilmaydi.
"""
from django.db import migrations

OLD = {
    'uz': '<p>Işga joylaşiş böyiça foydali havolalar:</p>',
    'ru': '<p>Полезные ссылки по трудоустройству:</p>',
    'en': '<p>Useful links for employment:</p>',
    'zh': '<p>就业实用链接：</p>',
}
NEW = {
    'uz': '<h2>Işga joylaşiş uçun foydali havolalar</h2>'
          '<p>Talabalar va bitiruvçilar uçun böş iş örinlari, amaliyot va karyera imkoniyatlari bir joyda. '
          'Yangi e’lonlar universitet va Karyera markazining Telegram kanallarida, davlat va xususiy sektordagi '
          'vakansiyalar esa quyidagi saytlarda e’lon qilinadi.</p>'
          '<p>Rezyume tayyorlaş yoki iş tanlaşda yordam kerak bölsa, '
          '<a href="https://karyera.uzswlu.uz/" target="_blank" rel="noopener">Karyera markazi</a>ga murojaat qiling.</p>',
    'ru': '<h2>Полезные ссылки по трудоустройству</h2>'
          '<p>Вакансии, стажировки и карьерные возможности для студентов и выпускников — в одном месте. '
          'Новые объявления публикуются в Telegram-каналах университета и Карьерного центра, а вакансии '
          'государственного и частного сектора — на сайтах ниже.</p>'
          '<p>Если нужна помощь с резюме или выбором работы, обращайтесь в '
          '<a href="https://karyera.uzswlu.uz/" target="_blank" rel="noopener">Карьерный центр</a>.</p>',
    'en': '<h2>Useful links for finding a job</h2>'
          '<p>Vacancies, internships and career opportunities for students and graduates in one place. '
          'New announcements are posted in the Telegram channels of the university and the Career Center, '
          'and public and private sector vacancies are listed on the websites below.</p>'
          '<p>If you need help with your CV or choosing a job, contact the '
          '<a href="https://karyera.uzswlu.uz/" target="_blank" rel="noopener">Career Center</a>.</p>',
    'zh': '<h2>就业实用链接</h2>'
          '<p>为在校生和毕业生汇集职位空缺、实习和职业发展机会。最新通知发布在大学和职业发展中心的 Telegram 频道，'
          '公共和私营部门的职位空缺可在以下网站查看。</p>'
          '<p>如需简历撰写或求职方面的帮助，请联系'
          '<a href="https://karyera.uzswlu.uz/" target="_blank" rel="noopener">职业发展中心</a>。</p>',
}


def forward(apps, schema_editor):
    Page = apps.get_model('pages', 'Page')
    for p in Page.objects.filter(slug='vakansiya'):
        body = dict(p.body or {})
        for lang, old in OLD.items():
            if (body.get(lang) or '').strip() in ('', old):
                body[lang] = NEW[lang]
        if body != p.body:
            Page.objects.filter(pk=p.pk).update(body=body)


class Migration(migrations.Migration):
    dependencies = [('pages', '0057_brm_legacy_document_links')]
    operations = [migrations.RunPython(forward, migrations.RunPython.noop)]
