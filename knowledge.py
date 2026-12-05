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
            container.add_widget(FaParagraph(ftext=txt))

برای متن فارسی طولانی از `FaParagraph` و برای یک خط از `FaLabel` (ویژگی ftext) استفاده کنید؛
متن فارسی را مستقیم در `text` یک Label معمولی نگذارید (حروف جدا نمایش داده می‌شوند).
"""

SHOW_TITLE = True   # False = پنجره کاملاً خالی (بدون نام دارو در بالا)


def fill_info(container, med, app):
    """پنجرهٔ اطلاعات دارو را پر کنید. فعلاً عمداً خالی است."""
    return


def find_interactions(meds):
    """
    فهرست هشدارهای تداخل بین داروهای کاربر؛ لیستی از رشته‌های فارسی برگردانید.
    اگر لیست خالی نباشد بعد از ذخیرهٔ دارو نمایش داده می‌شود. فعلاً خالی.
    """
    return []
