"""شکل‌دهی متن فارسی/عربی در Kivy، انتخاب فونت و کمک‌های راست‌به‌چپ."""
import os
import re

import i18n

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
_AR = re.compile('[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]')


def has_arabic(s):
    return bool(_AR.search(str(s)))


def sh(s):
    """متن منطقی -> متن قابل نمایش. متن لاتین در حالت English دست‌نخورده می‌ماند."""
    s = str(s)
    if not s:
        return ''
    fa = i18n.LANG == 'fa'
    if not (fa or has_arabic(s)):
        return s
    if arabic_reshaper is not None:
        s = arabic_reshaper.reshape(s)
    if get_display is not None:
        try:
            s = get_display(s, base_dir='R' if fa else 'L')
        except TypeError:
            s = get_display(s)
    return s


fa = sh   # نام قدیمی


def _first(paths):
    for p in paths:
        if os.path.exists(p):
            return p
    return None


def font_fa():
    return _first([
        os.path.join(_HERE, 'fonts', 'Vazirmatn-Regular.ttf'),
        os.path.join(_HERE, 'fonts', 'Vazirmatn.ttf'),
        '/system/fonts/NotoNaskhArabic-Regular.ttf',
        '/system/fonts/NotoSansArabic-Regular.ttf',
        '/system/fonts/NotoSansArabicUI-Regular.ttf',
        os.path.join(_HERE, 'fonts', 'DejaVuSans.ttf'),
    ]) or 'Roboto'


def font_en():
    return _first([
        os.path.join(_HERE, 'fonts', 'Inter-Regular.ttf'),
        os.path.join(_HERE, 'fonts', 'Inter.ttf'),
    ]) or 'Roboto'


def font():
    return font_fa() if i18n.LANG == 'fa' else font_en()


def font_for(text):
    """متن کاربر (نام دارو) هر زبانی بود نمایش داده شود."""
    return font_fa() if has_arabic(text) else font()


def align():
    return 'right' if i18n.LANG == 'fa' else 'left'


def rl(items):
    """ترتیب بصری: در فارسی اولین مورد سمت راست است (در Kivy باید آخر اضافه شود)."""
    items = list(items)
    return list(reversed(items)) if i18n.LANG == 'fa' else items


def stack_orient():
    return 'rl-tb' if i18n.LANG == 'fa' else 'lr-tb'


def wrap_lines(text, width, font_name=None, font_size=14):
    """شکستن متن منطقی به خط‌ها بر اساس عرض پیکسلی (هر خط جدا شکل‌دهی می‌شود)."""
    from kivy.core.text import Label as CoreLabel
    cl = CoreLabel(font_name=font_name or font(), font_size=font_size)
    out = []
    for para in str(text).split('\n'):
        cur = ''
        for w in para.split():
            t = (cur + ' ' + w).strip()
            if cur and cl.get_extents(sh(t))[0] > width:
                out.append(cur)
                cur = w
            else:
                cur = t
        out.append(cur)
    return out
