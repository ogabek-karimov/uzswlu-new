"""Qabul sahifasining admin tahrirlaydigan matnlari uchun boshlang'ich qiymatlar (avval saytda qattiq yozilgan edi).

Migratsiya (0016) va yangi yil yaratish (nusxasiz) shu qiymatlarni beradi; keyin hammasi admin → Qabul yillari'da.
Karta belgilari (`icon`) — saytdagi tayyor ro'yxatdan (frontend: ADMISSION_ICONS).
"""
from copy import deepcopy

CARD_ICONS = ('wallet', 'award', 'graduation-cap', 'book-open', 'file-text', 'calendar', 'info', 'users')

LEAD = {
    'uz': 'Bakalavriat, magistratura va doktoranturaga hujjat topşiriş — bir sahifada: qadamlar, yönalişlar, narxlar va grantlar.',
    'ru': 'Подача документов в бакалавриат, магистратуру и докторантуру — на одной странице: шаги, направления, стоимость и гранты.',
    'en': 'Applying to bachelor’s, master’s and doctoral programmes — all on one page: steps, programmes, fees and grants.',
    'zh': '本科、硕士和博士报名——一页了解：步骤、专业、费用和助学金。',
}
STEPS_TITLE = {'uz': 'Tört qadamda talaba böling', 'ru': 'Станьте студентом в четыре шага', 'en': 'Become a student in four steps', 'zh': '四步成为我校学生'}
STEPS = [
    {'title': {'uz': 'Yönaliş tanlang', 'ru': 'Выберите направление', 'en': 'Choose a programme', 'zh': '选择专业'},
     'text': {'uz': 'Bakalavriat va magistratura yönalişlari bilan tanişing.', 'ru': 'Ознакомьтесь с направлениями бакалавриата и магистратуры.',
              'en': 'Explore our bachelor\'s and master\'s programmes.', 'zh': '了解本科与硕士专业。'}},
    {'title': {'uz': 'Ariza topşiring', 'ru': 'Подайте заявление', 'en': 'Apply', 'zh': '提交申请'},
     'text': {'uz': 'Hujjatlarni onlayn tarzda yuboring.', 'ru': 'Отправьте документы онлайн.', 'en': 'Submit your documents online.', 'zh': '在线提交材料。'}},
    {'title': {'uz': 'Imtihon', 'ru': 'Экзамены', 'en': 'Exams', 'zh': '考试'},
     'text': {'uz': 'Test sinovlari va ijodiy imtihonlar jadvali.', 'ru': 'Расписание тестов и творческих экзаменов.',
              'en': 'Schedule of tests and creative exams.', 'zh': '笔试与专业考试安排。'}},
    {'title': {'uz': 'Talaba böling', 'ru': 'Станьте студентом', 'en': 'Become a student', 'zh': '成为学生'},
     'text': {'uz': 'Natijalar e’lon qilinadi, şartnoma rasmiylaştiriladi.', 'ru': 'Результаты публикуются, оформляется договор.',
              'en': 'Results are published and the contract is signed.', 'zh': '公布录取结果并签订合同。'}},
]
CARDS = [
    {'icon': 'wallet', 'url': '/tolov-kontrakt-miqdori',
     'title': {'uz': 'Kontrakt narxlari', 'ru': 'Стоимость обучения', 'en': 'Tuition fees', 'zh': '学费标准'},
     'text': {'uz': 'Narx daraja va ta’lim şakliga boğliq. Tölovni bölib tölaş mumkin.', 'ru': 'Стоимость зависит от уровня и формы обучения. Оплату можно вносить частями.',
              'en': 'Fees depend on the level and mode of study. Payment can be made in instalments.', 'zh': '学费取决于层次和学习形式，可分期支付。'},
     'cta': {'uz': 'Narxlar jadvali', 'ru': 'Таблица стоимости', 'en': 'Fee table', 'zh': '学费表'}},
    {'icon': 'award', 'url': '/talim-grantlar-soni',
     'title': {'uz': 'Grant va stipendiyalar', 'ru': 'Гранты и стипендии', 'en': 'Grants and scholarships', 'zh': '公费名额与奖学金'},
     'text': {'uz': 'Davlat granti örinlari, nomli stipendiyalar va imtiyozlar haqida.', 'ru': 'О государственных грантах, именных стипендиях и льготах.',
              'en': 'State-funded places, named scholarships and benefits.', 'zh': '国家公费名额、冠名奖学金和优惠政策。'},
     'cta': {'uz': 'Batafsil', 'ru': 'Подробнее', 'en': 'Learn more', 'zh': '了解更多'}},
]


def fill(year) -> bool:
    """Bo'sh maydonlarga boshlang'ich qiymat (allaqachon to'ldirilganiga tegilmaydi). O'zgargan bo'lsa True."""
    changed = False
    for field, value in (('lead', LEAD), ('steps_title', STEPS_TITLE), ('steps', STEPS), ('cards', CARDS)):
        if not getattr(year, field):
            setattr(year, field, deepcopy(value))
            changed = True
    return changed
