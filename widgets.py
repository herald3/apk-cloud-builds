"""ویجت‌های پایه: متن فارسی، دکمه، آیکن‌های رسم‌شده، ورودی‌ها و خانهٔ جدول."""
import math

from kivy.core.text import Label as CoreLabel
from kivy.graphics import (Color, Rectangle, RoundedRectangle, Line, Mesh, Ellipse,
                           PushMatrix, PopMatrix, Rotate)
from kivy.metrics import dp, sp
from kivy.properties import StringProperty, BooleanProperty, NumericProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

import i18n
import logic as L
import theme as T
from rtl import sh, font, font_for, align, wrap_lines, has_arabic


def paint(widget, color, radius=0, border=None, bw=1.0):
    """پس‌زمینهٔ ثابت (گرد اختیاری) پشت ویجت."""
    ln = None
    with widget.canvas.before:
        Color(*color)
        shape = (RoundedRectangle(pos=widget.pos, size=widget.size, radius=[radius])
                 if radius else Rectangle(pos=widget.pos, size=widget.size))
        if border:
            Color(*border)
            if radius:
                ln = Line(rounded_rectangle=(widget.x, widget.y, widget.width, widget.height, radius),
                          width=bw)
            else:
                ln = Line(rectangle=(widget.x, widget.y, widget.width, widget.height), width=bw)

    def upd(*_):
        shape.pos, shape.size = widget.pos, widget.size
        if ln is not None:
            if radius:
                ln.rounded_rectangle = (widget.x, widget.y, widget.width, widget.height, radius)
            else:
                ln.rectangle = (widget.x, widget.y, widget.width, widget.height)
    widget.bind(pos=upd, size=upd)
    return shape


def text_w(ftext, size=None, bold=False, name=None):
    cl = CoreLabel(font_name=name or font_for(ftext), font_size=size or sp(14), bold=bold)
    return cl.get_extents(sh(ftext))[0]


# ---------------------------------------------------------------- متن
class FaLabel(Label):
    """برچسب دوزبانه: متن منطقی را در ftext بدهید."""
    ftext = StringProperty('')

    def __init__(self, **kw):
        kw.setdefault('halign', align())
        kw.setdefault('valign', 'middle')
        kw.setdefault('color', T.INK)
        kw.setdefault('font_size', sp(14))
        kw.setdefault('font_name', font())
        super().__init__(**kw)
        self.bind(size=self._ts, ftext=self._upd)
        self._ts()
        self._upd()

    def _ts(self, *a):
        self.text_size = (self.width, self.height)

    def _upd(self, *a):
        self.font_name = font_for(self.ftext)
        self.text = sh(self.ftext)


class FaParagraph(Label):
    """پاراگراف چندخطی (هر خط جدا شکل‌دهی می‌شود)."""
    ftext = StringProperty('')

    def __init__(self, **kw):
        kw.setdefault('halign', align())
        kw.setdefault('valign', 'top')
        kw.setdefault('color', T.INK)
        kw.setdefault('font_size', sp(13))
        kw.setdefault('font_name', font())
        kw.setdefault('size_hint_y', None)
        super().__init__(**kw)
        self.bind(width=self._upd, ftext=self._upd)
        self._upd()

    def _upd(self, *a):
        w = max(self.width - dp(4), 50)
        lines = wrap_lines(self.ftext, w, self.font_name, self.font_size)
        self.text = '\n'.join(sh(l) for l in lines)
        self.text_size = (self.width, None)
        self.texture_update()
        self.height = max(self.texture_size[1], dp(18)) + dp(4)


class Btn(ButtonBehavior, Label):
    """دکمهٔ گرد تخت. selected=True رنگ انتخاب می‌گیرد. fit=True عرض را با متن تنظیم می‌کند."""
    ftext = StringProperty('')
    selected = BooleanProperty(False)

    def __init__(self, ftext='', bg=None, fg=None, sel_bg=None, radius=None,
                 fit=False, pad=dp(14), **kw):
        kw.setdefault('halign', 'center')
        kw.setdefault('valign', 'middle')
        kw.setdefault('font_size', sp(14))
        kw.setdefault('font_name', font())
        kw.setdefault('color', fg or T.INK)
        super().__init__(**kw)
        self.bg = bg or T.SURF2
        self.sel_bg = sel_bg or T.ACCENT
        self.radius = dp(10) if radius is None else radius
        self.fit, self.pad = fit, pad
        self.ftext = ftext
        self.bind(size=self._ts, pos=self._draw, ftext=self._upd,
                  selected=self._draw, state=self._draw)
        self._ts()
        self._upd()

    def _ts(self, *a):
        self.text_size = (self.width, self.height)
        self._draw()

    def _upd(self, *a):
        self.font_name = font_for(self.ftext)
        self.text = sh(self.ftext)
        if self.fit:
            self.width = text_w(self.ftext, self.font_size, self.bold, self.font_name) + 2 * self.pad

    def _draw(self, *a):
        self.canvas.before.clear()
        col = self.sel_bg if self.selected else self.bg
        if self.state == 'down':
            col = tuple(max(0, c - .08) for c in col[:3]) + (col[3],)
        with self.canvas.before:
            Color(*col)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[self.radius])
            Color(*(T.ACCENT_EDGE if self.selected else T.LINE_STRONG))
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self.radius),
                 width=dp(1.4) if self.selected else 1)


def primary_btn(ftext, **kw):
    kw.setdefault('bg', T.GREEN)
    kw.setdefault('fg', T.WHITE)
    kw.setdefault('bold', True)
    return Btn(ftext, **kw)


# ---------------------------------------------------------------- آیکن‌های رسم‌شده
class IconBtn(ButtonBehavior, Widget):
    """آیکن‌های pencil, trash, close, tick, play, up, down, chev_down, chev_up, chev_l, chev_r"""

    def __init__(self, kind, color=None, box=None, **kw):
        kw.setdefault('size_hint', (None, None))
        kw.setdefault('size', (dp(34), dp(34)))
        super().__init__(**kw)
        self.kind, self.color, self.box = kind, color or T.INK, box
        self.bind(pos=self.draw, size=self.draw, state=self.draw)
        self.draw()

    def draw(self, *a):
        self.canvas.clear()
        cx, cy = self.center_x, self.center_y
        s = min(self.width, self.height) * 0.28
        k = self.kind
        with self.canvas:
            if self.box:
                Color(*(self.box if self.state == 'normal' else T.LINE))
                RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8)])
            Color(*self.color)
            w = dp(1.7)
            if k == 'pencil':
                Line(points=[cx - s, cy - s, cx - s, cy - s * .35, cx + s * .5, cy + s * 1.2,
                             cx + s * 1.1, cy + s * .6, cx - s * .45, cy - s, cx - s, cy - s], width=w)
                Line(points=[cx + s * .1, cy + s * .8, cx + s * .7, cy + s * .2], width=w)
            elif k == 'trash':
                Line(points=[cx - s * 1.1, cy + s * .7, cx + s * 1.1, cy + s * .7], width=w)
                Line(points=[cx - s * .35, cy + s * .7, cx - s * .35, cy + s * 1.1,
                             cx + s * .35, cy + s * 1.1, cx + s * .35, cy + s * .7], width=w)
                Line(points=[cx - s * .8, cy + s * .7, cx - s * .6, cy - s * 1.1,
                             cx + s * .6, cy - s * 1.1, cx + s * .8, cy + s * .7], width=w)
            elif k == 'close':
                Line(points=[cx - s, cy - s, cx + s, cy + s], width=dp(2))
                Line(points=[cx - s, cy + s, cx + s, cy - s], width=dp(2))
            elif k == 'tick':
                Line(points=[cx - s * 1.1, cy, cx - s * .3, cy - s * .8, cx + s * 1.2, cy + s * .9],
                     width=dp(2.2))
            elif k == 'play':
                Mesh(vertices=[cx - s * .6, cy - s, 0, 0, cx - s * .6, cy + s, 0, 0,
                               cx + s, cy, 0, 0], indices=[0, 1, 2], mode='triangle_fan')
            elif k in ('up', 'down'):
                d = 1 if k == 'up' else -1
                Mesh(vertices=[cx - s, cy - d * s * .5, 0, 0, cx + s, cy - d * s * .5, 0, 0,
                               cx, cy + d * s * .7, 0, 0], indices=[0, 1, 2], mode='triangle_fan')
            elif k in ('chev_down', 'chev_up'):
                d = -1 if k == 'chev_down' else 1
                Line(points=[cx - s, cy - d * s * .5, cx, cy + d * s * .5, cx + s, cy - d * s * .5],
                     width=dp(2))
            elif k in ('chev_l', 'chev_r'):
                d = -1 if k == 'chev_l' else 1
                Line(points=[cx - d * s * .5, cy - s, cx + d * s * .5, cy, cx - d * s * .5, cy + s],
                     width=dp(2))


class Switch(ButtonBehavior, Widget):
    active = BooleanProperty(False)

    def __init__(self, **kw):
        kw.setdefault('size_hint', (None, None))
        kw.setdefault('size', (dp(54), dp(30)))
        super().__init__(**kw)
        self.bind(pos=self.draw, size=self.draw, active=self.draw)
        self.draw()

    def draw(self, *a):
        self.canvas.clear()
        with self.canvas:
            Color(*(T.GREEN if self.active else T.LINE_STRONG))
            RoundedRectangle(pos=self.pos, size=self.size, radius=[self.height / 2])
            Color(*T.WHITE)
            r = self.height / 2 - dp(3)
            on_right = self.active if i18n.LANG == 'en' else not self.active
            cx = self.right - self.height / 2 if on_right else self.x + self.height / 2
            Ellipse(pos=(cx - r, self.center_y - r), size=(2 * r, 2 * r))

    def on_release(self):
        self.active = not self.active


class DoseIcon(Widget):
    def __init__(self, dose, **kw):
        kw.setdefault('size_hint', (None, None))
        kw.setdefault('size', (dp(20), dp(20)))
        super().__init__(**kw)
        self.dose = dose
        self.bind(pos=self.draw, size=self.draw)
        self.draw()

    def draw(self, *a):
        self.canvas.clear()
        cx, cy = self.center_x, self.center_y
        r = min(self.width, self.height) / 2 - dp(2)
        if r <= 2:
            return
        with self.canvas:
            Color(*T.INK)
            Line(circle=(cx, cy, r), width=dp(1.3))
            if self.dose in ('half', 'three'):
                Line(points=[cx, cy - r, cx, cy + r], width=dp(1.1))
            if self.dose == 'three':
                Line(points=[cx - r, cy, cx + r, cy], width=dp(1.1))


class SwatchBtn(ButtonBehavior, Widget):
    """نمونهٔ کوچک هاشور/سیاه/رنگ برای راهنما و انتخاب سبک."""

    def __init__(self, kind, selected=False, **kw):
        kw.setdefault('size_hint', (None, None))
        kw.setdefault('size', (dp(26), dp(22)))
        super().__init__(**kw)
        self.kind, self.selected = kind, selected
        self.bind(pos=self.draw, size=self.draw)
        self.draw()

    def draw(self, *a):
        self.canvas.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        with self.canvas:
            fill = {'taken': T.TAKEN, 'stop': T.STOP}.get(self.kind, T.SURF if self.kind != 'open' else T.ACCENT)
            Color(*fill)
            Rectangle(pos=(x, y), size=(w, h))
            if self.kind == 'solid':
                Color(*T.BLACK)
                Rectangle(pos=(x + 2, y + 2), size=(w - 4, h - 4))
            elif self.kind == 'hatch':
                Color(*T.BLACK)
                hatch(x + 2, y + 2, w - 4, h - 4, dp(3))
            Color(*(T.LATE if self.kind == 'late' else (T.ACCENT_EDGE if self.selected else T.LINE_STRONG)))
            if self.kind == 'late':
                Line(rectangle=(x, y, w, h), width=1.2, dash_length=dp(3), dash_offset=dp(2))
            else:
                Line(rectangle=(x, y, w, h), width=dp(2) if self.selected else 1)


class VTab(ButtonBehavior, Widget):
    """نوار عمودی با متن چرخیده (پایین به بالا)."""
    ftext = StringProperty('')

    def __init__(self, ftext, **kw):
        super().__init__(**kw)
        self.ftext = ftext
        self.bind(pos=self.draw, size=self.draw, state=self.draw, ftext=self.draw)
        self.draw()

    def draw(self, *a):
        self.canvas.clear()
        if self.width < 4 or self.height < 4:
            return
        cl = CoreLabel(text=sh(self.ftext), font_name=font(), font_size=sp(17), bold=True)
        cl.refresh()
        tex = cl.texture
        with self.canvas:
            Color(*(T.TAKEN if self.state == 'down' else T.ACCENT))
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)])
            Color(*T.ACCENT_EDGE)
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(10)), width=1.2)
            if tex:
                PushMatrix()
                Rotate(angle=90, origin=self.center)
                Color(*T.INK)
                tw, th = tex.size
                Rectangle(texture=tex, size=(tw, th),
                          pos=(self.center_x - tw / 2, self.center_y - th / 2))
                PopMatrix()


# ---------------------------------------------------------------- ورودی‌ها
class FaInput(FloatLayout):
    """ورودی متن (فارسی یا لاتین): TextInput شفاف + Label شکل‌داده‌شده روی آن."""
    value = StringProperty('')

    def __init__(self, hint='', maxlen=60, **kw):
        kw.setdefault('size_hint_y', None)
        kw.setdefault('height', dp(44))
        super().__init__(**kw)
        self.hint = hint
        self.ti = TextInput(multiline=False, font_name=font_fa_or_main(), font_size=sp(15),
                            foreground_color=(0, 0, 0, 0), cursor_color=T.INK,
                            background_normal='', background_active='',
                            background_color=T.SURF2, padding=[dp(10), dp(11)],
                            write_tab=False, size_hint=(1, 1), pos_hint={'x': 0, 'y': 0})
        self.ti.input_filter = lambda s, u: s
        self.maxlen = maxlen
        self.lbl = FaLabel(size_hint=(1, 1), pos_hint={'x': 0, 'y': 0},
                           font_size=sp(15), padding=(dp(10), 0))
        self.add_widget(self.ti)
        self.add_widget(self.lbl)
        self.ti.bind(text=self._t)
        self._t()

    @property
    def text(self):
        return self.ti.text

    @text.setter
    def text(self, v):
        self.ti.text = v

    def _t(self, *a):
        if len(self.ti.text) > self.maxlen:
            self.ti.text = self.ti.text[:self.maxlen]
            return
        self.value = self.ti.text
        if self.ti.text:
            self.lbl.color = T.INK
            self.lbl.ftext = self.ti.text
            self.lbl.halign = 'right' if has_arabic(self.ti.text) else align() if i18n.LANG == 'en' else 'right'
        else:
            self.lbl.color = T.MUTED
            self.lbl.halign = align()
            self.lbl.ftext = self.hint


def font_fa_or_main():
    return font()


class NumField(TextInput):
    """عدد/ساعت لاتین (کیبورد عددی)؛ مقدار را با callback می‌دهد."""

    def __init__(self, hint='', allow_colon=False, width=dp(84), on_value=None, maxlen=5, **kw):
        kw.setdefault('multiline', False)
        kw.setdefault('size_hint', (None, None))
        kw.setdefault('size', (width, dp(36)))
        kw.setdefault('halign', 'center')
        kw.setdefault('background_normal', '')
        kw.setdefault('background_active', '')
        kw.setdefault('background_color', T.SURF2)
        kw.setdefault('font_size', sp(15))
        kw.setdefault('padding', [dp(6), dp(8)])
        kw.setdefault('input_type', 'number' if not allow_colon else 'text')
        kw.setdefault('hint_text', hint)
        kw.setdefault('font_name', 'Roboto')
        super().__init__(**kw)
        self.allow_colon, self.on_value, self.maxlen = allow_colon, on_value, maxlen

    def insert_text(self, substring, from_undo=False):
        tbl = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')
        s = ''.join(c for c in substring.translate(tbl) if c.isdigit() or (self.allow_colon and c == ':'))
        s = s[:max(0, self.maxlen - len(self.text))]
        return super().insert_text(s, from_undo=from_undo)


class TimeField(BoxLayout):
    """ساعت HH:MM اختیاری با دکمهٔ پاک‌کردن."""

    def __init__(self, value, on_change, **kw):
        kw.setdefault('size_hint', (None, None))
        kw.setdefault('size', (dp(130), dp(36)))
        kw.setdefault('spacing', dp(4))
        super().__init__(**kw)
        self.on_change = on_change
        self.val = value or ''
        self.nf = NumField(hint=i18n.t('time_hint').replace('۰', '0').replace('۸', '8'),
                           allow_colon=True, width=dp(88))
        self.nf.text = self.val
        self.nf.bind(focus=self._focus, on_text_validate=lambda *_: self._commit(True))
        self.nf.bind(text=self._typing)
        self.clear_btn = IconBtn('close', color=T.MUTED, size=(dp(30), dp(36)))
        self.clear_btn.bind(on_release=self._clear)
        for w in rl_widgets([self.nf, self.clear_btn]):
            self.add_widget(w)
        self.clear_btn.opacity = 1 if self.val else 0
        self.clear_btn.disabled = not self.val

    def _typing(self, _w, text):
        if len(text) >= 4 and L.norm_time(text) and len(text) == 5:
            self._commit(False)

    def _focus(self, _w, f):
        if not f:
            self._commit(True)

    def _commit(self, fix):
        v = L.norm_time(self.nf.text)
        if self.nf.text and not v:
            if fix:
                self.nf.text = self.val
            return
        if fix and v != self.nf.text:
            self.nf.text = v
        if v != self.val:
            self.val = v
            self.clear_btn.opacity = 1 if v else 0
            self.clear_btn.disabled = not v
            self.on_change(v)

    def _clear(self, *a):
        self.nf.text = ''
        self.val = ''
        self.clear_btn.opacity = 0
        self.clear_btn.disabled = True
        self.on_change('')


def rl_widgets(items):
    from rtl import rl
    return rl(items)


# ---------------------------------------------------------------- هاشور و خانهٔ جدول
def hatch(x, y, w, h, step=None):
    """هاشور مورّب ریز، داخل مستطیل بریده می‌شود (تک‌خط)."""
    step = step or dp(4)
    verts, idx = [], []
    c = -h
    while c < w:
        x0 = max(c, 0)
        x1 = min(c + h, w)
        if x1 > x0:
            n = len(verts) // 4
            verts += [x + x0, y + x0 - c, 0, 0, x + x1, y + x1 - c, 0, 0]
            idx += [n, n + 1]
        c += step
    if not idx:
        return None
    return Mesh(vertices=verts, indices=idx, mode='lines')


def paint_off(x, y, w, h, style):
    Color(*T.BLACK)
    if style == 'solid':
        Rectangle(pos=(x, y), size=(w, h))
    else:
        hatch(x, y, w, h)


def slot_grid(n):
    return n if n <= 3 else (2 if n == 4 else 3)


def slot_rects(x, y, w, h, n):
    """مستطیل هر نوبت؛ نوبت اول سمت شروع (راست در فارسی، چپ در English)."""
    cols = slot_grid(n)
    rows = math.ceil(n / cols)
    sw, sh_ = w / cols, h / rows
    out = []
    for i in range(n):
        r, c = divmod(i, cols)
        if i18n.LANG == 'fa':
            c = cols - 1 - c
        out.append((x + c * sw, y + h - (r + 1) * sh_, sw, sh_))
    return out


def dose_parts(dose, rect):
    """-> (بخش‌های قابل مصرف, بخش‌های خالی/هاشور). بخش مصرف از سمت شروع."""
    x, y, w, h = rect
    if dose == 'full':
        return [rect], []
    fa = i18n.LANG == 'fa'
    hw, hh = w / 2, h / 2
    xs, xe = (x + hw, x) if fa else (x, x + hw)     # نیمهٔ شروع / نیمهٔ پایان
    if dose == 'half':
        return [(xs, y, hw, h)], [(xe, y, hw, h)]
    return ([(xs, y + hh, hw, hh), (xe, y + hh, hw, hh), (xs, y, hw, hh)],
            [(xe, y, hw, hh)])


_tex_cache = {}


def label_tex(text, size, color=(0, 0, 0, 1), bold=False):
    key = (text, round(size, 1), tuple(color), bold, i18n.LANG)
    t = _tex_cache.get(key)
    if t is None:
        cl = CoreLabel(text=sh(text), font_name=font_for(text), font_size=size, bold=bold,
                       color=color, halign='center')
        cl.refresh()
        t = cl.texture
        if len(_tex_cache) > 400:
            _tex_cache.clear()
        _tex_cache[key] = t
    return t


def draw_text(cx, cy, text, size, maxw, color=T.INK, bold=False):
    t = label_tex(text, size, color, bold)
    if not t:
        return
    w, h = t.size
    if w > maxw and w > 0:
        k = maxw / w
        w, h = w * k, h * k
    Color(1, 1, 1, 1)
    Rectangle(texture=t, pos=(cx - w / 2, cy - h / 2), size=(w, h))


def blend(a, b, k):
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(4))


class Cell(Widget):
    """خانهٔ جدول: mode = on | off | stop | gone"""

    def __init__(self, app, med, day, **kw):
        super().__init__(**kw)
        self.app, self.med, self.day = app, med, day
        self.iso = L.d2s(day)
        self.is_today = (day == app.today)
        self._p = (0, 0)
        if not L.listed(med, day):
            self.mode = 'stop' if L.manual_ended(med, day) else 'gone'
        elif L.scheduled(med, day):
            self.mode = 'on'
        else:
            self.mode = 'off'
        self.slots = L.slots_for(med) if self.mode == 'on' else []
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *a):
        self.canvas.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        if w <= 1 or h <= 1:
            return
        style = self.app.store.settings.get('off', 'hatch')
        with self.canvas:
            base = T.SURF2
            if self.is_today and self.mode != 'stop':
                base = blend(T.SURF2, T.TODAY, self.app.pulse)
            Color(*base)
            Rectangle(pos=(x, y), size=(w, h))
            if self.mode == 'stop':
                Color(*T.STOP)
                Rectangle(pos=(x, y), size=(w, h))
                draw_text(x + w / 2, y + h / 2, i18n.t('stop_cell'), sp(10), w - dp(6), T.WHITE, True)
            elif self.mode == 'off':
                paint_off(x + dp(2), y + dp(2), w - dp(4), h - dp(4), style)
            elif self.mode == 'on':
                self._draw_slots(style)
            Color(*T.LINE)
            Line(rectangle=(x, y, w, h), width=1)
            if self.is_today:
                Color(*blend(T.LINE, T.TODAY_EDGE, self.app.pulse))
                Line(points=[x, y + h, x + w, y + h], width=dp(1.4))
                Line(points=[x, y, x + w, y], width=dp(1.4))

    def _draw_slots(self, style):
        pad = dp(2)
        rects = slot_rects(self.x + pad, self.y + pad, self.width - 2 * pad,
                           self.height - 2 * pad, len(self.slots))
        now = self.app.now
        nm = now.hour * 60 + now.minute
        for i, (r, s) in enumerate(zip(rects, self.slots)):
            taken = self.app.store.is_taken(self.med['id'], self.iso, i)
            late = (self.is_today and not taken and s['time'] and L.to_min(s['time']) < nm)
            use, off = dose_parts(s['dose'], r)
            for u in use:
                Color(*(T.TAKEN if taken else T.ACCENT))
                Rectangle(pos=(u[0], u[1]), size=(u[2], u[3]))
            for o in off:
                paint_off(o[0] + 1, o[1] + 1, o[2] - 2, o[3] - 2, style)
            Color(*T.LINE_STRONG)
            x, y, w, h = r
            if s['dose'] != 'full':
                if s['dose'] == 'half':
                    Line(points=[x + w / 2, y, x + w / 2, y + h], width=1)
                else:
                    Line(points=[x + w / 2, y, x + w / 2, y + h], width=1)
                    Line(points=[x, y + h / 2, x + w, y + h / 2], width=1)
            Color(*(T.LATE if late else T.LINE_STRONG))
            if late:
                Line(rectangle=(x + 1, y + 1, w - 2, h - 2), width=dp(1.3),
                     dash_length=dp(3), dash_offset=dp(2))
            else:
                Line(rectangle=r, width=1)
            u0 = use[0]
            tx, ty = u0[0] + u0[2] / 2, u0[1] + u0[3] / 2
            size = sp(8.5) if w < dp(36) else sp(10)
            ink = T.TAKEN_INK if taken else T.INK
            lift = u0[3] * .14 if taken else 0
            if s['time']:
                a, b = i18n.fmt_time(s['time']).split(' ', 1)     # ساعت و ق.ظ/ب.ظ در دو خط جدا
                draw_text(tx, ty + size * .65 + lift, a, size, u0[2] - dp(2), ink)
                draw_text(tx, ty - size * .55 + lift, b, size, u0[2] - dp(2), ink)
            else:
                draw_text(tx, ty + lift, i18n.t('dose_n', i18n.num(i + 1)), size, u0[2] - dp(2), ink)
            if taken:
                sz = min(u0[2], u0[3]) * 0.12
                cy = u0[1] + u0[3] * .2
                Color(*T.TAKEN_INK)
                Line(points=[tx - sz, cy, tx - sz / 3, cy - sz * .8, tx + sz, cy + sz * .9],
                     width=dp(1.5))

    def on_touch_down(self, t):
        if self.mode == 'on' and self.collide_point(*t.pos):
            t.grab(self)
            self._p = t.pos
            return True
        return super().on_touch_down(t)

    def on_touch_up(self, t):
        if t.grab_current is self:
            t.ungrab(self)
            if abs(t.x - self._p[0]) < dp(10) and abs(t.y - self._p[1]) < dp(10):
                self._hit(t.pos)
            return True
        return super().on_touch_up(t)

    def _hit(self, pos):
        pad = dp(2)
        rects = slot_rects(self.x + pad, self.y + pad, self.width - 2 * pad,
                           self.height - 2 * pad, len(self.slots))
        for i, (r, s) in enumerate(zip(rects, self.slots)):
            if r[0] <= pos[0] <= r[0] + r[2] and r[1] <= pos[1] <= r[1] + r[3]:
                use, _ = dose_parts(s['dose'], r)
                if any(u[0] <= pos[0] <= u[0] + u[2] and u[1] <= pos[1] <= u[1] + u[3] for u in use):
                    self.app.on_slot(self.med['id'], self.iso, i)
                return
