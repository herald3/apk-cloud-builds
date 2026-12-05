"""ویجت‌های راست‌به‌چپ، خانهٔ جدول و فرم دارو."""
import math
import datetime as dt

from kivy.graphics import Color, Rectangle, Line, Mesh
from kivy.metrics import dp, sp
from kivy.properties import StringProperty, BooleanProperty, ListProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

import theme as T
from rtl import fa, FONT, wrap_lines
import logic as L
from jalali import WEEKDAYS


# ---------------------------------------------------------------- متن فارسی
class FaLabel(Label):
    """Label فارسی: متن منطقی را در ftext بدهید."""
    ftext = StringProperty('')

    def __init__(self, **kw):
        kw.setdefault('font_name', FONT)
        kw.setdefault('halign', 'right')
        kw.setdefault('valign', 'middle')
        kw.setdefault('color', T.INK)
        kw.setdefault('font_size', sp(14))
        super().__init__(**kw)
        self.bind(size=self._ts, ftext=self._upd)
        self._ts()
        self._upd()

    def _ts(self, *a):
        self.text_size = (self.width, self.height)

    def _upd(self, *a):
        self.text = fa(self.ftext)


class FaParagraph(Label):
    """پاراگراف چندخطی فارسی (هر خط جدا شکل‌دهی می‌شود)."""
    ftext = StringProperty('')

    def __init__(self, **kw):
        kw.setdefault('font_name', FONT)
        kw.setdefault('halign', 'right')
        kw.setdefault('valign', 'top')
        kw.setdefault('color', T.INK)
        kw.setdefault('font_size', sp(14))
        kw.setdefault('size_hint_y', None)
        super().__init__(**kw)
        self.bind(width=self._upd, ftext=self._upd)
        self._upd()

    def _upd(self, *a):
        w = max(self.width - dp(4), 50)
        lines = wrap_lines(self.ftext, w, self.font_name, self.font_size)
        self.text = '\n'.join(fa(l) for l in lines)
        self.text_size = (self.width, None)
        self.texture_update()
        self.height = max(self.texture_size[1], dp(20)) + dp(6)


class FaButton(Button):
    ftext = StringProperty('')

    def __init__(self, **kw):
        kw.setdefault('font_name', FONT)
        kw.setdefault('background_normal', '')
        kw.setdefault('background_down', '')
        kw.setdefault('background_color', T.SURF2)
        kw.setdefault('color', T.INK)
        kw.setdefault('font_size', sp(14))
        super().__init__(**kw)
        self.bind(ftext=self._upd)
        self._upd()

    def _upd(self, *a):
        self.text = fa(self.ftext)


class SelBtn(FaButton):
    selected = BooleanProperty(False)

    def __init__(self, **kw):
        super().__init__(**kw)
        self.bind(selected=self._sel)
        self._sel()

    def _sel(self, *a):
        self.background_color = T.ACCENT if self.selected else T.SURF2


class FaInput(FloatLayout):
    """ورودی متن فارسی: TextInput شفاف + Label شکل‌داده‌شده روی آن."""
    value = StringProperty('')

    def __init__(self, hint='', **kw):
        kw.setdefault('size_hint_y', None)
        kw.setdefault('height', dp(44))
        super().__init__(**kw)
        self.hint = hint
        self.ti = TextInput(multiline=False, font_name=FONT, font_size=sp(15),
                            foreground_color=(0, 0, 0, 0), cursor_color=T.INK,
                            background_normal='', background_active='',
                            background_color=T.SURF2, padding=[dp(10), dp(11)],
                            size_hint=(1, 1), pos_hint={'x': 0, 'y': 0})
        self.lbl = FaLabel(size_hint=(1, 1), pos_hint={'x': 0, 'y': 0},
                           font_size=sp(15), padding=(dp(10), 0))
        self.add_widget(self.ti)
        self.add_widget(self.lbl)
        self.ti.bind(text=self._t)
        self.bind(value=self._v)
        self._t()

    def _t(self, *a):
        self.value = self.ti.text
        if self.ti.text:
            self.lbl.color = T.INK
            self.lbl.ftext = self.ti.text
        else:
            self.lbl.color = T.MUTED
            self.lbl.ftext = self.hint

    def _v(self, *a):
        if self.ti.text != self.value:
            self.ti.text = self.value


def _latin_filter(substring, from_undo):
    tbl = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')
    return ''.join(c for c in substring.translate(tbl) if c.isdigit() or c == ':')


# ---------------------------------------------------------------- هاشور
def hatch(x, y, w, h, step=None):
    """هاشور مورّب ریز، دقیقاً داخل مستطیل بریده می‌شود (تک‌خط، بدون نقطه‌چین)."""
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
        # Mesh هنگام ساخت به canvas جاری اضافه می‌شود


class StyleSwatch(ButtonBehavior, Widget):
    """نمونهٔ کوچک هاشور/سیاه برای انتخاب سبک روزهای بدون مصرف."""

    def __init__(self, style, store, on_pick, **kw):
        kw.setdefault('size_hint', (None, None))
        kw.setdefault('size', (dp(28), dp(28)))
        super().__init__(**kw)
        self.style, self.store, self.on_pick = style, store, on_pick
        self.bind(pos=self.draw, size=self.draw)
        self.draw()

    def draw(self, *a):
        self.canvas.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        with self.canvas:
            Color(*T.SURF)
            Rectangle(pos=(x, y), size=(w, h))
            Color(*T.BLACK)
            if self.style == 'solid':
                Rectangle(pos=(x + 3, y + 3), size=(w - 6, h - 6))
            else:
                hatch(x + 3, y + 3, w - 6, h - 6, dp(3))
            sel = self.store.settings.get('off') == self.style
            Color(*(T.ACCENT_EDGE if sel else T.LINE_STRONG))
            Line(rectangle=(x, y, w, h), width=dp(2) if sel else 1)

    def on_release(self):
        self.on_pick(self.style)


# ---------------------------------------------------------------- خانهٔ جدول
def slot_rects(x, y, w, h, n):
    """مستطیل هر نوبت؛ نوبت اول سمت راست (RTL)."""
    cols = n if n <= 4 else 4
    rows = math.ceil(n / cols)
    sw, sh = w / cols, h / rows
    out = []
    for i in range(n):
        r, c = divmod(i, cols)
        c = cols - 1 - c
        out.append((x + c * sw, y + h - (r + 1) * sh, sw, sh))
    return out


def dose_parts(dose, rect):
    """-> (قسمت‌های قابل مصرف, قسمت‌های خالی/هاشور)"""
    x, y, w, h = rect
    if dose == 'whole':
        return [rect], []
    if dose == 'half':   # نیمهٔ راست مصرف، نیمهٔ چپ هاشور/سیاه
        hw = w / 2
        return [(x + hw, y, hw, h)], [(x, y, hw, h)]
    hw, hh = w / 2, h / 2   # سه‌چهارم: چهار بخش مثل علامت +، یکی خالی
    return ([(x + hw, y + hh, hw, hh), (x, y + hh, hw, hh), (x + hw, y, hw, hh)],
            [(x, y, hw, hh)])


class Cell(Widget):
    def __init__(self, app, med, day, **kw):
        super().__init__(**kw)
        self.app, self.med, self.day = app, med, day
        self.iso = L.d2s(day)
        self._p = (0, 0)
        c = L.course(med, day)
        if c == 'ended':
            self.mode = 'stop'
        elif c == 'before':
            self.mode = 'blank'
        elif L.scheduled(med, day, app.store.meds):
            self.mode = 'on'
        else:
            self.mode = 'off'
        self.n = len(L.slots_for(med)) if self.mode == 'on' else 0
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *a):
        self.canvas.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        if w <= 1 or h <= 1:
            return
        style = self.app.store.settings.get('off', 'hatch')
        with self.canvas:
            Color(*T.SURF2)
            Rectangle(pos=(x, y), size=(w, h))
            if self.mode == 'stop':
                Color(*T.STOP)
                Rectangle(pos=(x, y), size=(w, h))
            elif self.mode == 'off':
                paint_off(x, y, w, h, style)
            elif self.mode == 'on':
                self._draw_slots(style)
            Color(*T.LINE)
            Line(rectangle=(x, y, w, h), width=1)

    def _draw_slots(self, style):
        dose = self.med['dose']
        for i, r in enumerate(slot_rects(self.x, self.y, self.width, self.height, self.n)):
            taken = self.app.store.is_taken(self.iso, self.med['id'], i)
            use, off = dose_parts(dose, r)
            for u in use:
                Color(*(T.TAKEN if taken else T.ACCENT))
                Rectangle(pos=(u[0], u[1]), size=(u[2], u[3]))
            for o in off:
                paint_off(o[0], o[1], o[2], o[3], style)
            Color(*T.LINE_STRONG)
            if dose != 'whole':
                x, y, w, h = r
                Line(points=[x + w / 2, y, x + w / 2, y + h], width=1)
                if dose == 'three':
                    Line(points=[x, y + h / 2, x + w, y + h / 2], width=1)
            Line(rectangle=r, width=1)
            if taken:
                x, y, w, h = r
                s = min(w, h) * 0.22
                cx, cy = x + w / 2, y + h / 2
                Color(*T.TAKEN_INK)
                Line(points=[cx - s, cy, cx - s / 3, cy - s * .7, cx + s, cy + s * .8],
                     width=dp(1.6))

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
        for i, r in enumerate(slot_rects(self.x, self.y, self.width, self.height, self.n)):
            if r[0] <= pos[0] <= r[0] + r[2] and r[1] <= pos[1] <= r[1] + r[3]:
                use, _ = dose_parts(self.med['dose'], r)
                if any(u[0] <= pos[0] <= u[0] + u[2] and u[1] <= pos[1] <= u[1] + u[3]
                       for u in use):
                    self.app.store.toggle(self.iso, self.med['id'], i)
                    self.redraw()
                return


# ---------------------------------------------------------------- فرم دارو
class DoseIcon(Widget):
    def __init__(self, dose, **kw):
        super().__init__(**kw)
        self.dose = dose
        self.bind(pos=self.draw, size=self.draw)

    def draw(self, *a):
        self.canvas.clear()
        cx, cy = self.center_x, self.center_y
        r = min(self.width, self.height) / 2 - dp(3)
        if r <= 2:
            return
        with self.canvas:
            Color(*T.INK)
            Line(circle=(cx, cy, r), width=dp(1.3))
            if self.dose in ('half', 'three'):
                Line(points=[cx, cy - r, cx, cy + r], width=dp(1.1))
            if self.dose == 'three':
                Line(points=[cx - r, cy, cx + r, cy], width=dp(1.1))


class ToggleCard(ButtonBehavior, BoxLayout):
    selected = BooleanProperty(False)

    def __init__(self, **kw):
        super().__init__(**kw)
        self.bind(pos=self._bg, size=self._bg, selected=self._bg)

    def _bg(self, *a):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*(T.ACCENT if self.selected else T.SURF2))
            Rectangle(pos=self.pos, size=self.size)
            if self.selected:
                Color(*T.ACCENT_EDGE)
                Line(rectangle=(self.x, self.y, self.width, self.height), width=1.2)


class Choice(GridLayout):
    """ردیف دکمه‌های انتخابی راست‌به‌چپ. options: [(key, متن)]"""

    def __init__(self, options, value, cols=4, **kw):
        n = len(options)
        cols = min(cols, n)
        rows = math.ceil(n / cols)
        super().__init__(cols=cols, spacing=dp(4), size_hint_y=None,
                         height=rows * dp(40) + (rows - 1) * dp(4), **kw)
        self.value = value
        self.on_change = None
        self.btns = {}
        order = []
        for i in range(0, n, cols):
            chunk = list(options[i:i + cols])
            chunk += [None] * (cols - len(chunk))
            order += chunk[::-1]
        for o in order:
            if o is None:
                self.add_widget(Widget())
                continue
            b = SelBtn(ftext=o[1], font_size=sp(13))
            b.selected = (o[0] == value)
            b.bind(on_release=lambda _b, k=o[0]: self.set(k))
            self.btns[o[0]] = b
            self.add_widget(b)

    def set(self, k):
        self.value = k
        for kk, b in self.btns.items():
            b.selected = (kk == k)
        if self.on_change:
            self.on_change(k)


class DoseChoice(BoxLayout):
    def __init__(self, value, **kw):
        super().__init__(spacing=dp(6), size_hint_y=None, height=dp(66), **kw)
        self.value = value
        self.cards = {}
        for d in reversed(L.DOSES):      # راست: نیم، وسط: سه‌چهارم، چپ: کامل
            card = ToggleCard(orientation='vertical', padding=dp(3))
            card.add_widget(DoseIcon(d))
            card.add_widget(FaLabel(ftext={'half': 'نیم', 'three': 'سه‌چهارم',
                                           'whole': 'کامل'}[d],
                                    halign='center', size_hint_y=None, height=dp(18),
                                    font_size=sp(12)))
            card.selected = (d == value)
            card.bind(on_release=lambda _c, k=d: self.set(k))
            self.cards[d] = card
            self.add_widget(card)

    def set(self, k):
        self.value = k
        for kk, c in self.cards.items():
            c.selected = (kk == k)


def _field(title, widget):
    box = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(3))
    box.add_widget(FaLabel(ftext=title, size_hint_y=None, height=dp(20),
                           font_size=sp(12), color=T.MUTED))
    box.add_widget(widget)
    box._h = dp(20) + dp(3) + widget.height
    box.height = box._h
    return box


class MedForm(ModalView):
    """فرم افزودن/ویرایش دارو. کلیک روی مداد همین فرم را کامل باز می‌کند."""

    def __init__(self, med, is_new, on_save, on_delete, on_stop, **kw):
        super().__init__(size_hint=(.94, .94), background='', background_color=(0, 0, 0, 0),
                         overlay_color=(0, 0, 0, .45), **kw)
        self.med, self.is_new = dict(med), is_new
        self.on_save, self.on_delete, self.on_stop = on_save, on_delete, on_stop
        root = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(8))
        with root.canvas.before:
            Color(*T.SURF)
            self._bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda *_: setattr(self._bg, 'pos', root.pos),
                  size=lambda *_: setattr(self._bg, 'size', root.size))
        root.add_widget(FaLabel(ftext='داروی جدید' if is_new else 'ویرایش دارو',
                                size_hint_y=None, height=dp(30), font_size=sp(18), bold=True))
        sv = ScrollView(do_scroll_x=False)
        body = BoxLayout(orientation='vertical', spacing=dp(10), size_hint_y=None)
        body.bind(minimum_height=body.setter('height'))
        m = self.med

        self.f_name = FaInput(hint='نام دارو')
        self.f_name.ti.text = m['name']
        body.add_widget(_field('نام دارو', self.f_name))

        opts = [('every%d' % h, 'هر %d ساعت' % h) for h in L.EVERY] + \
               [('daily', 'روزانه'), ('alt', 'یک روز درمیان'), ('weekly', 'هفتگی')]
        cur = ('every%d' % m['every']) if m['kind'] == 'every' else m['kind']
        self.f_kind = Choice([(k, fa_digits(t)) for k, t in opts], cur, cols=4)
        self.f_kind.on_change = lambda k: self._cond()
        body.add_widget(_field('برنامهٔ مصرف', self.f_kind))

        self.f_dose = DoseChoice(m['dose'])
        body.add_widget(_field('مقدار هر نوبت', self.f_dose))

        self.f_time = TextInput(multiline=False, input_filter=_latin_filter, text=m['time'],
                                hint_text='08:00', font_size=sp(15), size_hint_y=None,
                                height=dp(44), halign='center', background_normal='',
                                background_active='', background_color=T.SURF2,
                                padding=[dp(10), dp(11)], input_type='number')
        body.add_widget(_field('ساعت اولین مصرف (اختیاری)', self.f_time))

        self.f_days = TextInput(multiline=False, input_filter='int',
                                text=str(m['days']) if m['days'] else '',
                                hint_text='—', font_size=sp(15), size_hint_y=None,
                                height=dp(44), halign='center', background_normal='',
                                background_active='', background_color=T.SURF2,
                                padding=[dp(10), dp(11)], input_type='number')
        body.add_widget(_field('تا چند روز مصرف شود؟ (اختیاری؛ بعد از آن خانه‌ها قرمز می‌شود)',
                               self.f_days))

        self.f_wd = Choice([(str(i), w) for i, w in enumerate(WEEKDAYS)], str(m['weekday']), cols=4)
        self.w_wd = _field('روز هفته', self.f_wd)
        body.add_widget(self.w_wd)

        today = dt.date.today()
        self._today = today
        cur_a = 'auto'
        if m.get('anchor'):
            cur_a = 'today' if m['anchor'] == L.d2s(today) else (
                'tomorrow' if m['anchor'] == L.d2s(today + dt.timedelta(days=1)) else 'keep')
        ao = [('auto', 'خودکار'), ('today', 'از امروز'), ('tomorrow', 'از فردا')]
        if cur_a == 'keep':
            ao.append(('keep', 'تاریخ فعلی'))
        self.f_anchor = Choice(ao, cur_a, cols=4)
        self.w_anchor = _field('شروع روزهای مصرف', self.f_anchor)
        body.add_widget(self.w_anchor)

        sv.add_widget(body)
        root.add_widget(sv)

        row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        # RTL: ذخیره سمت راست
        if not is_new:
            row.add_widget(FaButton(ftext='حذف', background_color=T.SURF2, color=T.STOP,
                                    on_release=lambda *_: self._del()))
            stopped = bool(m.get('stopped'))
            row.add_widget(FaButton(ftext='ادامهٔ مصرف' if stopped else 'توقف مصرف',
                                    color=T.STOP if not stopped else T.INK,
                                    on_release=lambda *_: self._stop()))
        row.add_widget(FaButton(ftext='لغو', on_release=lambda *_: self.dismiss()))
        row.add_widget(FaButton(ftext='ذخیره', background_color=T.TAKEN, color=T.TAKEN_INK,
                                bold=True, on_release=lambda *_: self._save()))
        root.add_widget(row)
        self.add_widget(root)
        self._cond()

    def _cond(self):
        k = self.f_kind.value
        self._show(self.w_wd, k == 'weekly')
        self._show(self.w_anchor, k == 'alt')

    @staticmethod
    def _show(w, on):
        w.opacity = 1 if on else 0
        w.disabled = not on
        w.height = w._h if on else 0

    def _save(self):
        m = self.med
        m['name'] = self.f_name.value.strip()
        k = self.f_kind.value
        if k.startswith('every'):
            m['kind'], m['every'] = 'every', int(k[5:])
        else:
            m['kind'] = k
        m['dose'] = self.f_dose.value
        m['time'] = L.norm_time(self.f_time.text)
        m['days'] = int(self.f_days.text) if self.f_days.text.strip().isdigit() else 0
        m['weekday'] = int(self.f_wd.value)
        a = self.f_anchor.value
        if a == 'today':
            m['anchor'] = L.d2s(self._today)
        elif a == 'tomorrow':
            m['anchor'] = L.d2s(self._today + dt.timedelta(days=1))
        elif a == 'auto':
            m['anchor'] = ''
        if m['kind'] != 'alt' and a != 'keep':
            m['anchor'] = ''
        self.dismiss()
        self.on_save(L.normalize(m))

    def _del(self):
        self.dismiss()
        self.on_delete(self.med['id'])

    def _stop(self):
        self.dismiss()
        self.on_stop(self.med['id'])


def fa_digits(s):
    return s
