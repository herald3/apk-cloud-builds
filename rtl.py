"""پشتیبانی فارسی/راست‌به‌چپ برای Kivy (شکل‌دهی حروف + ترتیب بصری + ارقام فارسی)."""
import os

try:
    import arabic_reshaper
except Exception:  # pragma: no cover
    arabic_reshaper = None
try:
    from bidi.algorithm import get_display
except Exception:  # pragma: no cover
    try:
        from bidi import get_display
    except Exception:
        get_display = None

_HERE = os.path.dirname(os.path.abspath(__file__))
_P = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')


def digits(s):
    return str(s).translate(_P)


def fa(s):
    """متن منطقی -> متن قابل نمایش در Kivy."""
    s = digits(s)
    if not s:
        return ''
    if arabic_reshaper is not None:
        s = arabic_reshaper.reshape(s)
    if get_display is not None:
        try:
            s = get_display(s, base_dir='R')
        except TypeError:
            s = get_display(s)
    return s


def _find_font():
    cands = [
        os.path.join(_HERE, 'fonts', 'Vazirmatn-Regular.ttf'),   # اگر خودتان اضافه کنید
        os.path.join(_HERE, 'fonts', 'Vazirmatn.ttf'),
        '/system/fonts/NotoNaskhArabic-Regular.ttf',
        '/system/fonts/NotoSansArabic-Regular.ttf',
        '/system/fonts/NotoSansArabicUI-Regular.ttf',
        os.path.join(_HERE, 'fonts', 'DejaVuSans.ttf'),
    ]
    for p in cands:
        if os.path.exists(p):
            return p
    return 'Roboto'


FONT = _find_font()


def wrap_lines(text, width, font_name=None, font_size=14):
    """شکستن متن منطقی به خط‌ها بر اساس عرض پیکسلی (هر خط جدا شکل‌دهی می‌شود)."""
    from kivy.core.text import Label as CoreLabel
    cl = CoreLabel(font_name=font_name or FONT, font_size=font_size)
    out = []
    for para in str(text).split('\n'):
        cur = ''
        for w in para.split():
            t = (cur + ' ' + w).strip()
            if cur and cl.get_extents(fa(t))[0] > width:
                out.append(cur)
                cur = w
            else:
                cur = t
        out.append(cur)
    return out
