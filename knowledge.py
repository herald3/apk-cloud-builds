"""
اینجا همان جایی است که بانک اطلاعاتی داروها را خودتان اضافه می‌کنید.

با کلیک روی نام هر دارو یک پنجرهٔ خالی باز می‌شود و `fill_info` صدا زده می‌شود.
`container` یک BoxLayout عمودی خالی است؛ هر ویجتی که بخواهید به آن اضافه کنید.

نمونهٔ استفاده (فعلاً غیرفعال):

    from widgets import FaParagraph
    DB = {'استامینوفن': 'متن راهنما ...'}

    def fill_info(container, med, app):
        txt = DB.get(med['name'].strip())
        if txt:
            container.add_widget(FaParagraph(ftext=txt))   # در حالت English هم کار می‌کند

برای متن فارسی طولانی از `FaParagraph` و برای یک خط از `FaLabel` (ویژگی ftext) استفاده کنید؛
متن فارسی را مستقیم در `text` یک Label معمولی نگذارید (حروف جدا نمایش داده می‌شوند).
"""

USE_WIKIPEDIA = True   # False = پنجرهٔ خالی (برای بانک اطلاعاتی خودتان)
SHOW_TITLE = True   # False = پنجره کاملاً خالی (بدون نام دارو در بالا)


def fill_info(container, med, app):
    """پنجرهٔ اطلاعات دارو: به‌طور پیش‌فرض از ویکی‌پدیا پر می‌شود (wiki_ui.py).
    برای بانک اطلاعاتی خودتان USE_WIKIPEDIA را False کنید و این تابع را پر کنید."""
    if USE_WIKIPEDIA:
        import wiki_ui
        wiki_ui.fill(container, med, app)


def find_interactions(meds):
    """
    فهرست هشدارهای تداخل بین داروهای کاربر؛ لیستی از رشته‌های فارسی برگردانید.
    اگر لیست خالی نباشد بعد از ذخیرهٔ دارو نمایش داده می‌شود. فعلاً خالی.
    """
    return []


# ----------------------------------------------------------------------------
# مدل‌ها و دوزها: فهرست دستی که ته پنجرهٔ اطلاعات (بخش «انواع و دوزها») نشان داده می‌شود.
# هر ورودی: نام‌های قابل تطبیق (بخشی از نامی که کاربر نوشته)، عنوان، توضیح، ردیف‌های (نام، مشخصات) و منبع.
# متن‌ها دوزبانه‌اند: (فارسی, English). فقط اطلاعاتی را اضافه کنید که از منبع معتبر دارید.
VARIANTS = [
    {
        'match': ['قرص آهن', 'مکمل آهن', 'آهن', 'iron', 'ferrous', 'فروس'],
        'title': ('انواع قرص آهن و مقدار آهن عنصری', 'Iron tablet types and elemental iron'),
        'note': ('برای دوز، مقدار «آهن عنصری» مهم است نه وزن کل قرص. مقدار آهن عنصری روی جعبه یا برگهٔ داروی شما '
                 'نوشته شده؛ دوز را پزشک تعیین می‌کند.',
                 'For dosing, what matters is the amount of elemental iron, not the weight of the whole tablet. '
                 'It is printed on your box or leaflet; your doctor sets the dose.'),
        'rows': [
            (('فروس سولفات', 'Ferrous sulfate'),
             ('۲۰٪ آهن عنصری. قرص ۳۲۵ میلی‌گرمی ≈ ۶۵ میلی‌گرم آهن عنصری.',
              '20% elemental iron. A 325 mg tablet ≈ 65 mg elemental iron.')),
            (('فروس فومارات', 'Ferrous fumarate'),
             ('۳۳٪ آهن عنصری. قرص ۳۲۴ میلی‌گرمی ≈ ۱۰۶ میلی‌گرم آهن عنصری.',
              '33% elemental iron. A 324 mg tablet ≈ 106 mg elemental iron.')),
            (('فروس گلوکونات', 'Ferrous gluconate'),
             ('۱۲٪ آهن عنصری. قرص ۲۴۰ میلی‌گرمی ≈ ۲۷ میلی‌گرم و قرص ۳۲۴ میلی‌گرمی ≈ ۳۷٫۵ میلی‌گرم آهن عنصری.',
              '12% elemental iron. A 240 mg tablet ≈ 27 mg and a 324 mg tablet ≈ 37.5 mg elemental iron.')),
            (('فروس بیس‌گلیسینات (کِلات آمینواسید)', 'Ferrous bisglycinate (amino acid chelate)'),
             ('حدود ۲۰٪ آهن عنصری.', 'About 20% elemental iron.')),
        ],
        'source': ('منبع: Nutrients 2023 (جدول ۳)، J Nutr 2023 (جدول ۳)، Harriet Lane Handbook',
                   'Source: Nutrients 2023 (Table 3), J Nutr 2023 (Table 3), Harriet Lane Handbook'),
    },
]


def _norm(s):
    return (s or '').replace('\u200c', '').replace('ي', 'ی').replace('ك', 'ک').strip().lower()


def find_variants(name):
    """ورودی‌های VARIANTS که با نام دارو می‌خوانند."""
    n = _norm(name)
    return [v for v in VARIANTS if n and any(_norm(a) in n for a in v['match'])]
