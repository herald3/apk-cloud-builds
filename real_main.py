"""Mio Planner - Kivy edition (Android 14+ target).

Screens (bottom tabs): Calendar, Goals, Finance.
Everything is stored in the app's private folder (App.user_data_dir) as JSON.
Persian (fa) uses the Jalali calendar and arabic-reshaper + python-bidi so letters connect.
"""
import datetime as dt
import math
import os
import re

from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.slider import Slider
from kivy.uix.spinner import Spinner
from kivy.uix.switch import Switch
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex

import core
import icon_rules

try:                                   # text shaping for Persian
    import arabic_reshaper
    try:
        from bidi.algorithm import get_display
    except Exception:                  # newer python-bidi
        from bidi import get_display
except Exception:                      # still runs, letters just won't connect
    arabic_reshaper = None
    get_display = None

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")

# ------------------------------------------------------------------ fonts
# Put Vazirmatn-Regular.ttf / Vazirmatn-Bold.ttf in assets/fonts for the nicest Persian.
# DejaVu Sans (bundled) also has every Persian letter, so the app works out of the box.
def _font(*names):
    for n in names:
        p = os.path.join(ASSETS, "fonts", n)
        if os.path.exists(p):
            return p
    return None

_reg = _font("Vazirmatn-Regular.ttf", "DejaVuSans.ttf")
_bold = _font("Vazirmatn-Bold.ttf", "DejaVuSans-Bold.ttf") or _reg
if _reg:
    # Re-register the default name so every widget (TextInput, Spinner, ...) uses it.
    LabelBase.register(name="Roboto", fn_regular=_reg, fn_bold=_bold)

# ------------------------------------------------------------------ strings
L = {
    "en": dict(
        app="Mio Planner", calendar="Calendar", goals="Goals", finance="Finance", close="Close",
        plans_n=lambda n: "1 plan" if n == 1 else "%d plans" % n,
        add_plan="Add plan", edit_plan="Edit plan", save="Save", cancel="Cancel", sure="Sure?",
        title_ph="What are you planning?", time_ph="Time (HH:MM)", note_ph="Note (optional)",
        no_plans="Nothing planned yet.", settings="Settings", language="Language", dark="Dark mode",
        color="Color", currency="Currency", restore="Restore sample data",
        add_goal="Add goal", edit_goal="Edit goal", goal_name="Goal name", target="Target", unit="Unit",
        current="Current progress", no_goals="No goals yet. Add your first one.",
        add_tx="Add transaction", edit_tx="Edit transaction", desc="Description", amount="Amount",
        date="Date", no_tx="No transactions this month.", monthly="Monthly",
        income="Income", withdraw="Withdrawal", purchase="Purchase", saving="Saving",
        deposits="Deposits", withdrawals="Withdrawals", purchases="Purchases", spent="Spent",
        balance="Left over", today="Today", notes="Notes", saved="Saved", save_fail="Could not save",
        note_ph2="Write your notes here...", fin_title="Financial Transactions", goals_title="My Goals",
        date_hint="YYYY-MM-DD", bad_date="Invalid date", bad_num="Enter a valid number",
        need_title="Please write a title",
    ),
    "fa": dict(
        app="میو پلنر", calendar="تقویم", goals="اهداف", finance="مالی", close="بستن",
        plans_n=lambda n: "%d برنامه" % n,
        add_plan="افزودن برنامه", edit_plan="ویرایش برنامه", save="ذخیره", cancel="انصراف", sure="مطمئنی؟",
        title_ph="چه برنامه‌ای داری؟", time_ph="ساعت (مثلاً 18:30)", note_ph="یادداشت (اختیاری)",
        no_plans="هنوز برنامه‌ای نیست.", settings="تنظیمات", language="زبان", dark="حالت تاریک",
        color="رنگ", currency="واحد پول", restore="بازگردانی داده‌های نمونه",
        add_goal="افزودن هدف", edit_goal="ویرایش هدف", goal_name="نام هدف", target="مقدار هدف", unit="واحد",
        current="پیشرفت فعلی", no_goals="هنوز هدفی نیست. اولین هدف را اضافه کن.",
        add_tx="افزودن تراکنش", edit_tx="ویرایش تراکنش", desc="شرح", amount="مبلغ",
        date="تاریخ", no_tx="در این ماه تراکنشی نیست.", monthly="ماهانه",
        income="درآمد", withdraw="برداشت", purchase="خرید", saving="پس‌انداز",
        deposits="واریزی", withdrawals="برداشت", purchases="خرید", spent="خرج‌شده",
        balance="باقی‌مانده", today="امروز", notes="یادداشت‌ها", saved="ذخیره شد", save_fail="ذخیره نشد",
        note_ph2="یادداشت‌هایت را اینجا بنویس...", fin_title="تراکنش‌های مالی", goals_title="اهداف من",
        date_hint="مثلاً 1405/08/25", bad_date="تاریخ نامعتبر", bad_num="یک عدد معتبر وارد کن",
        need_title="عنوان را بنویس",
    ),
}
LANG_NAMES = [("en", "English"), ("fa", "فارسی")]
ARABIC_RE = re.compile(r"[؀-ۿ]")
ASCII_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def app():
    return App.get_running_app()


def tr(key, *a):
    v = L.get(app().lang, L["en"]).get(key, L["en"].get(key, key))
    return v(*a) if callable(v) else v


def fx(text):
    """Shape + reorder text for display (Persian). Safe for any other text."""
    s = str(text)
    if arabic_reshaper and get_display and ARABIC_RE.search(s):
        try:
            return get_display(arabic_reshaper.reshape(s))
        except Exception:
            return s
    return s


def dg(x):
    return core.digits(x, app().lang)


def icon_src(name):
    p = os.path.join(ASSETS, "icons", name + ".png")
    return p if os.path.exists(p) else os.path.join(ASSETS, "icons", "other.png")


def icon_color(name):
    return get_color_from_hex(icon_rules.COLORS.get(name, "#6b7f72"))


def icon_of(p):
    return icon_rules.detect((p.get("title") or "") + " " + (p.get("note") or ""))


def parse_date(s, lang):
    """Accepts 2026-11-16 / 2026/11/16 and (fa) 1405/08/25. Returns date or None."""
    try:
        parts = [int(x) for x in re.split(r"[-/.\s]+", s.translate(ASCII_DIGITS).strip()) if x]
        if len(parts) != 3:
            return None
        y, m, d = parts
        if y < 1700:
            return dt.date(*core.j2g(y, m, d))
        return dt.date(y, m, d)
    except Exception:
        return None


def date_text(d, lang):
    if core.cal_of(lang) == "jalali":
        jy, jm, jd = core.g2j(d.year, d.month, d.day)
        return core.digits("%04d/%02d/%02d" % (jy, jm, jd), lang)
    return d.isoformat()


# ------------------------------------------------------------------ small widgets
def th(k):
    return app().th[k]


class Card(BoxLayout):
    """Rounded card with a thin border."""

    def __init__(self, bg=None, border=None, radius=12, **kw):
        super().__init__(**kw)
        self._bgc = bg or th("surface")
        self._bdc = border or th("line")
        self._rad = dp(radius)
        with self.canvas.before:
            self._c1 = Color(*self._bdc)
            self._r1 = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._rad])
            self._c2 = Color(*self._bgc)
            self._r2 = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._rad])
        self.bind(pos=self._upd, size=self._upd)

    def _upd(self, *a):
        self._r1.pos, self._r1.size = self.pos, self.size
        i = dp(1)
        self._r2.pos = (self.x + i, self.y + i)
        self._r2.size = (max(0, self.width - 2 * i), max(0, self.height - 2 * i))

    def set_colors(self, bg=None, border=None):
        if bg:
            self._c2.rgba = bg
        if border:
            self._c1.rgba = border


class CardBtn(ButtonBehavior, Card):
    def on_press(self):
        self.opacity = .75

    def on_release(self):
        self.opacity = 1


def lbl(text, size=14, bold=False, color=None, halign=None, height=None, **kw):
    fa = app().lang == "fa"
    l = Label(text=fx(text), font_size=sp(size), bold=bold, color=color or th("ink"),
              halign=halign or ("right" if fa else "left"), valign="middle", **kw)
    l.bind(size=lambda i, v: setattr(i, "text_size", (v[0], v[1])))
    if height:
        l.size_hint_y = None
        l.height = height
    return l


def icon_btn(name, tint=None, size=40, bg=None, border=None, on_release=None, radius=10, pad=8):
    b = CardBtn(bg=bg or th("surface"), border=border or th("line"), radius=radius,
                size_hint=(None, None), size=(dp(size), dp(size)), padding=dp(pad))
    b.add_widget(Image(source=icon_src(name), color=tint or th("ink"), fit_mode="contain"))
    if on_release:
        b.bind(on_release=lambda *_: on_release())
    return b


def text_btn(text, primary=False, on_release=None, height=44, **kw):
    bg = th("strong") if primary else th("surface")
    col = th("on_strong") if primary else th("ink")
    b = CardBtn(bg=bg, border=th("strong") if primary else th("line"), radius=10,
                size_hint_y=None, height=dp(height), padding=(dp(12), 0), **kw)
    b.add_widget(Label(text=fx(text), font_size=sp(14), bold=True, color=col))
    if on_release:
        b.bind(on_release=lambda *_: on_release())
    return b


def tinput(hint="", text="", multiline=False, numeric=False, height=44, **kw):
    t = TextInput(text=text, hint_text=fx(hint), multiline=multiline, write_tab=False,
                  font_size=sp(16), padding=(dp(10), dp(10)),
                  background_normal="", background_active="",
                  background_color=th("surface"), foreground_color=th("ink"),
                  hint_text_color=th("muted"), cursor_color=th("strong"),
                  halign="right" if app().lang == "fa" else "left",
                  input_filter="float" if numeric else None, size_hint_y=None, height=dp(height), **kw)
    with t.canvas.before:
        Color(*th("line"))
        ln = Line(rectangle=(t.x, t.y, t.width, t.height), width=dp(1))
    t.bind(pos=lambda *_: setattr(ln, "rectangle", (t.x, t.y, t.width, t.height)),
           size=lambda *_: setattr(ln, "rectangle", (t.x, t.y, t.width, t.height)))
    return t


class Bar(Widget):
    """Rounded progress bar: orange -> yellow -> green."""

    def __init__(self, pct=0, **kw):
        super().__init__(**kw)
        self.pct = pct
        self.size_hint_y = None
        self.height = dp(12)
        with self.canvas:
            Color(*th("soft"))
            self._bg = RoundedRectangle(radius=[dp(6)])
            self._fc = Color(*core.goal_rgb(pct), 1)
            self._fg = RoundedRectangle(radius=[dp(6)])
        self.bind(pos=self._u, size=self._u)

    def _u(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        self._fg.pos = self.pos
        self._fg.size = (max(dp(12), self.width * min(100, self.pct) / 100.0) if self.pct > 0 else 0, self.height)


class Dim(ModalView):
    """Modal base: dim background, back-button friendly."""

    def __init__(self, **kw):
        kw.setdefault("background", "")
        kw.setdefault("background_color", (0, 0, 0, .5))
        kw.setdefault("auto_dismiss", True)
        super().__init__(**kw)

    def open(self, *a, **k):
        app().modals.append(self)
        super().open(*a, **k)

    def on_dismiss(self):
        if self in app().modals:
            app().modals.remove(self)


def v_scroll(inner):
    sv = ScrollView(do_scroll_x=False, bar_width=dp(3))
    sv.add_widget(inner)
    return sv


def vbox(spacing=8, padding=0, **kw):
    b = BoxLayout(orientation="vertical", spacing=dp(spacing), padding=dp(padding) if not isinstance(padding, tuple) else padding,
                  size_hint_y=None, **kw)
    b.bind(minimum_height=b.setter("height"))
    return b


# ------------------------------------------------------------------ calendar cell
class DayCell(ButtonBehavior, BoxLayout):
    """One square day in the month grid."""

    def __init__(self, iso, day_label, plans, stars, is_today, match, dim, selected=False, **kw):
        super().__init__(orientation="vertical", padding=dp(2), spacing=0, **kw)
        self.iso = iso
        fill = th("soft") if (is_today or match or selected) else th("surface")
        if match:
            border, width = (.84, .16, .22, 1), dp(2.2)
        elif selected:
            border, width = th("strong"), dp(2.2)
        elif stars:
            border, width = th("strong"), dp(1 + stars * .9)      # deep green, thicker with more stars
        elif is_today:
            border, width = th("accent"), dp(1.3)
        else:
            border, width = th("line"), dp(1)
        with self.canvas.before:
            Color(*fill)
            self._bg = RoundedRectangle(radius=[dp(8)])
            Color(*border)
            self._ln = Line(rounded_rectangle=(0, 0, 10, 10, dp(8)), width=width)
        self.bind(pos=self._u, size=self._u)

        top = BoxLayout(size_hint_y=None, height=dp(16))
        num = Label(text=dg(day_label), font_size=sp(12), size_hint_x=None, width=dp(16),
                    bold=bool(stars or match or selected),
                    color=(.84, .16, .22, 1) if match else (th("on_strong") if is_today else th("ink")))
        if is_today and not match:
            with num.canvas.before:
                Color(*th("strong"))
                self._dot = Ellipse()
            num.bind(pos=self._ud, size=self._ud)
        top.add_widget(num)
        top.add_widget(Widget())
        for _ in range(stars):
            top.add_widget(Image(source=icon_src("ui_star_fill"), color=(.96, .71, 0, 1),
                                 size_hint=(None, 1), width=dp(7), fit_mode="contain"))
        self.add_widget(top)

        # three equal slots for the plan icons (a "+n" goes in the last slot when there are more)
        row = BoxLayout(spacing=dp(1))
        shown = []
        for p in plans:
            k = icon_of(p)
            if k not in shown:
                shown.append(k)
        if len(shown) > 3:
            extra = len(shown) - 2
            shown = shown[:2]
        else:
            extra = 0
        for k in shown:
            row.add_widget(Image(source=icon_src(k), color=icon_color(k), fit_mode="contain"))
        if extra:
            row.add_widget(Label(text=dg("+%d" % extra), font_size=sp(9), bold=True, color=th("muted")))
        for _ in range(3 - len(shown) - (1 if extra else 0)):
            row.add_widget(Widget())
        self.add_widget(row)
        if dim:
            self.opacity = .35

    def _u(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        self._ln.rounded_rectangle = (self.x + dp(.5), self.y + dp(.5), self.width - dp(1), self.height - dp(1), dp(8))

    def _ud(self, w, *a):
        s_ = min(w.width, w.height)
        self._dot.pos = (w.center_x - s_ / 2.0, w.center_y - s_ / 2.0)
        self._dot.size = (s_, s_)


# ------------------------------------------------------------------ loading screen (animated paw prints)
class PawLoader(FloatLayout):
    """White loading page. Paw prints walk up the screen one by one;
    only the last few steps stay visible, the older ones fade away."""

    N = 6            # paw slots on the path (same zig-zag as the loading picture)
    TRAIL = 4        # how many steps stay on screen
    STEP = .42       # seconds per step
    # vertical position of each paw in the picture, top -> bottom (0..1)
    YS = (0.109, 0.265, 0.428, 0.587, 0.734, 0.883)

    def __init__(self, on_done=None, min_secs=3.2, **kw):
        super().__init__(**kw)
        self._on_done = on_done
        self._n = 0
        self._finished = False
        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.paws = []
        for s_ in range(self.N):
            p_idx = self.N - 1 - s_                      # step 0 = bottom paw of the picture
            left = (p_idx % 2 == 0)
            img = Image(source=os.path.join(ASSETS, "brand", "paw_l.png" if left else "paw_r.png"),
                        size_hint=(None, None), opacity=0, fit_mode="contain")
            img._p = p_idx
            self.paws.append(img)
            self.add_widget(img)
        self.bind(pos=self._layout, size=self._layout)
        self._layout()
        self._ev = Clock.schedule_interval(self._step, self.STEP)
        Clock.schedule_once(self._step, 0.25)
        Clock.schedule_once(self.finish, min_secs)

    def _layout(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        W, H = self.size
        pw = min(W * .15, dp(70))
        area_h = min(H * .62, W * 1.5)
        top = self.y + (H + area_h) / 2.0 + H * .02          # y of the top of the walking area
        lo, hi = self.YS[0], self.YS[-1]
        for img in self.paws:
            p = img._p
            f = (self.YS[p] - lo) / (hi - lo)               # 0 at the top paw, 1 at the bottom paw
            cx = self.x + W / 2.0 + (-1 if p % 2 == 0 else 1) * W * .075
            cy = top - f * area_h
            tw, th_ = img.texture_size if img.texture else (1, 1)
            ph = pw * (th_ / float(tw)) if tw else pw
            img.size = (pw, ph)
            img.center = (cx, cy)

    def _step(self, *a):
        if self._finished:
            return
        paw = self.paws[self._n % self.N]
        Animation.cancel_all(paw)
        paw.opacity = 0
        Animation(opacity=1, d=.18).start(paw)
        old = self._n - self.TRAIL                          # the step that just fell out of the trail
        if old >= 0:
            o = self.paws[old % self.N]
            Animation.cancel_all(o)
            Animation(opacity=0, d=.35).start(o)
        self._n += 1
        self._layout()                                      # textures are loaded by now: fix paw sizes

    def finish(self, *a):
        if self._finished:
            return
        self._finished = True
        self._ev.cancel()
        anim = Animation(opacity=0, d=.35)
        anim.bind(on_complete=lambda *_: self._remove())
        anim.start(self)

    def _remove(self):
        if self.parent:
            self.parent.remove_widget(self)
        if self._on_done:
            self._on_done()

    def on_touch_down(self, touch):                         # block taps while loading
        return True


# ------------------------------------------------------------------ app
class MioApp(App):
    title = "Mio Planner"
    icon = os.path.join(ASSETS, "brand", "icon.png")

    def build(self):
        Window.softinput_mode = "below_target"          # keep the focused field above the keyboard
        self.store = core.Store(self.user_data_dir)
        self.lang = self.store.settings["lang"]
        self.th = core.theme(self.store.settings["hue"], self.store.settings["dark"])
        Window.clearcolor = self.th["bg"]
        t = core.today()
        self.vy, self.vm = core.view_of(t, self.lang)
        self.tab = "cal"
        self.filter = None
        self.sel_iso = None
        self.month_open = False
        self.modals = []
        self.armed = {}
        self.root_box = BoxLayout(orientation="vertical", padding=(dp(8), dp(6), dp(8), dp(6)), spacing=dp(6))
        Window.bind(on_keyboard=self.on_key)
        self.root_box.bind(on_touch_down=self.on_root_touch)
        self.rebuild()
        self.stage = FloatLayout()
        self.stage.add_widget(self.root_box)
        self.loader = PawLoader()
        self.stage.add_widget(self.loader)
        return self.stage

    # ---- lifecycle
    def on_pause(self):
        self.store.save()
        return True

    def on_resume(self):
        self.rebuild()

    def on_stop(self):
        self.store.save()

    def on_key(self, window, key, *a):
        if key == 27:                                    # Android back button
            if self.modals:
                self.modals[-1].dismiss()
                return True
            if self.tab != "cal":
                self.tab = "cal"
                self.rebuild()
                return True
        return False

    # ---- helpers
    @property
    def D(self):
        return self.store.data

    def cur(self):
        return self.store.settings["currency"]

    def arm(self, key):
        """Two-tap delete: first tap arms, second confirms. Returns True when confirmed."""
        if self.armed.get(key):
            self.armed.pop(key, None)
            return True
        self.armed[key] = True
        Clock.schedule_once(lambda dt_: self.armed.pop(key, None), 3)
        return False

    def mi(self):
        return core.month_info(self.vy, self.vm, self.lang)

    def month_range(self):
        mi = self.mi()
        a = mi["start"]
        b = a + dt.timedelta(days=mi["days"])
        return a.isoformat(), b.isoformat()

    def rebuild(self, *a):
        self.th = core.theme(self.store.settings["hue"], self.store.settings["dark"])
        Window.clearcolor = self.th["bg"]
        self.root_box.clear_widgets()
        self.root_box.add_widget(self.make_top())
        body = BoxLayout()
        self.root_box.add_widget(body)
        self.body = body
        self.root_box.add_widget(self.make_nav())
        self.refresh()

    def refresh(self):
        keep = None
        old = getattr(self, "cal_sv", None)
        if self.tab == "cal" and old is not None and old.parent is not None:
            keep = old.scroll_y
        self.body.clear_widgets()
        self.body.add_widget({"cal": self.make_calendar, "goals": self.make_goals, "fin": self.make_finance}[self.tab]())
        if keep is not None and self.tab == "cal":
            Clock.schedule_once(lambda *_: setattr(self.cal_sv, "scroll_y", keep), 0)

    # ---------------------------------------------------------------- top bar + nav
    def make_top(self):
        box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(92), spacing=dp(4))
        r1 = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        r1.add_widget(Image(source=icon_src("cat"), color=self.th["strong"], size_hint=(None, 1), width=dp(30), fit_mode="contain"))
        r1.add_widget(lbl(tr("app"), 20, True, self.th["strong"]))
        r1.add_widget(icon_btn("ui_gear", on_release=self.open_settings, size=40))
        box.add_widget(r1)

        r2 = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        years = list(range(self.vy - 8, self.vy + 9))
        sp_ = Spinner(text=dg(self.vy), values=[dg(y) for y in years], size_hint=(None, 1), width=dp(84),
                      font_size=sp(16), bold=True, background_normal="", background_color=self.th["surface"],
                      color=self.th["ink"])
        sp_.bind(text=lambda inst, val: self.pick_year(val))
        r2.add_widget(sp_)
        sv = ScrollView(do_scroll_y=False, bar_width=0)
        names = core.MONTHS["fa" if self.lang == "fa" else "en"]
        short = names if self.lang == "fa" else core.MONTHS_SHORT_EN
        strip = BoxLayout(size_hint_x=None, spacing=dp(4), padding=(0, dp(2)))
        strip.bind(minimum_width=strip.setter("width"))
        cm = core.view_of(core.today(), self.lang)
        for i, n in enumerate(short, start=1):
            sel = i == self.vm
            b = CardBtn(bg=self.th["strong"] if sel else self.th["surface"],
                        border=self.th["strong"] if sel else self.th["line"], radius=9,
                        size_hint=(None, 1), width=dp(66 if self.lang != "fa" else 78))
            b.add_widget(Label(text=fx(n), font_size=sp(14), bold=sel,
                               color=self.th["on_strong"] if sel else self.th["ink"]))
            b.bind(on_release=lambda w, m=i: self.pick_month(m))
            strip.add_widget(b)
        sv.add_widget(strip)
        r2.add_widget(sv)
        box.add_widget(r2)

        def center(*_):
            total = strip.width - sv.width
            if total > 0:
                x = (self.vm - 1) * dp(70) - sv.width / 2 + dp(35)
                sv.scroll_x = max(0, min(1, x / total))
        Clock.schedule_once(center, .05)
        return box

    def pick_year(self, val):
        try:
            y = int(str(val).translate(ASCII_DIGITS))
        except Exception:
            return
        if y != self.vy:
            self.vy = y
            self.after_month_change()

    def pick_month(self, m):
        self.vm = m
        self.after_month_change()

    def after_month_change(self):
        self.filter = None
        self.sel_iso = None
        self.rebuild()

    def ensure_sel(self):
        """Selected day must be inside the shown month: today if possible, else the 1st."""
        a, b = self.month_range()
        if not self.sel_iso or not (a <= self.sel_iso < b):
            t = core.today().isoformat()
            self.sel_iso = t if a <= t < b else a
        return self.sel_iso

    def make_nav(self):
        nav = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(6))
        for key, icon in (("cal", "ui_cal"), ("goals", "ui_goal"), ("fin", "ui_wallet")):
            sel = self.tab == key
            b = CardBtn(bg=self.th["strong"] if sel else self.th["surface"],
                        border=self.th["strong"] if sel else self.th["line"], radius=14,
                        orientation="vertical", padding=(0, dp(5)))
            b.add_widget(Image(source=icon_src(icon), color=self.th["on_strong"] if sel else self.th["ink"],
                               size_hint=(1, .6), fit_mode="contain"))
            b.add_widget(Label(text=fx({"cal": tr("calendar"), "goals": tr("goals"), "fin": tr("finance")}[key]),
                               font_size=sp(11), bold=sel, color=self.th["on_strong"] if sel else self.th["muted"],
                               size_hint=(1, .4)))
            b.bind(on_release=lambda w, k=key: self.set_tab(k))
            nav.add_widget(b)
        return nav

    def set_tab(self, k):
        self.tab = k
        self.rebuild()

    # ---------------------------------------------------------------- calendar
    def make_calendar(self):
        mi = self.mi()
        sel = self.ensure_sel()
        root = Card(orientation="vertical", padding=dp(8), spacing=dp(4))
        # header: month + year, and today's MM/DD in the display calendar
        head = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(8))
        head.add_widget(lbl("%s %s" % (core.month_name(self.vy, self.vm, self.lang), dg(self.vy)), 20, True))
        head.add_widget(lbl(core.short_md(core.today(), self.lang), 14, True, self.th["muted"], size_hint_x=None, width=dp(60)))
        root.add_widget(head)

        dow = GridLayout(cols=7, size_hint_y=None, height=dp(20), spacing=dp(4))
        for w in core.WEEKDAYS["fa" if self.lang == "fa" else "en"]:
            dow.add_widget(Label(text=fx(w), font_size=sp(11), bold=True, color=self.th["muted"]))
        root.add_widget(dow)

        total = mi["offset"] + mi["days"]
        rows = int(math.ceil(total / 7.0))
        # square cells: row height always equals the column width
        grid = GridLayout(cols=7, spacing=dp(4), size_hint_y=None, row_force_default=True)

        def fit(*_):
            cell = max(dp(20), (grid.width - 6 * grid.spacing[0]) / 7.0)
            grid.row_default_height = cell
            grid.height = rows * cell + (rows - 1) * grid.spacing[1]
        grid.bind(width=fit)
        fit()

        used = {}
        matches = []
        tiso = core.today().isoformat()
        for i in range(rows * 7):
            n = i - mi["offset"] + 1
            if n < 1 or n > mi["days"]:
                grid.add_widget(Widget())
                continue
            d = mi["start"] + dt.timedelta(days=n - 1)
            iso = d.isoformat()
            plans = self.store.plans_on(iso)
            for p in plans:
                k = icon_of(p)
                used[k] = used.get(k, 0) + 1
            hit = bool(self.filter) and any(icon_of(p) == self.filter for p in plans)
            if hit:
                matches.append(dg(n))
            cell = DayCell(iso, n, plans, self.D["marks"].get(iso, 0), iso == tiso, hit,
                           bool(self.filter) and not hit, selected=(iso == sel))
            cell.bind(on_release=lambda w: self.tap_day(w.iso))
            grid.add_widget(cell)
        self.grid = grid
        if self.filter and self.filter not in used:
            self.filter = None

        # grid + the chosen day's plans scroll together (small screens still reach every plan)
        inner = vbox(8)
        inner.add_widget(grid)
        tasks = self.make_day_tasks(sel)
        inner.add_widget(tasks)
        self.tasks_box = tasks
        sv = ScrollView(do_scroll_x=False, bar_width=dp(3))
        sv.add_widget(inner)
        root.add_widget(sv)
        self.cal_sv = sv

        # filter dock: only icons used this month
        dock_box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(66 if self.filter else 48))
        dsv = ScrollView(do_scroll_y=False, bar_width=0, size_hint_y=None, height=dp(46))
        strip = BoxLayout(size_hint_x=None, spacing=dp(6), padding=(dp(2), dp(3)))
        strip.bind(minimum_width=strip.setter("width"))
        for k in sorted(used, key=lambda k: (-used[k], k)):
            on = self.filter == k
            b = CardBtn(bg=(.84, .16, .22, 1) if on else self.th["surface"],
                        border=(.84, .16, .22, 1) if on else self.th["line"], radius=10,
                        size_hint=(None, None), size=(dp(40), dp(40)), padding=dp(8))
            b.add_widget(Image(source=icon_src(k), color=(1, 1, 1, 1) if on else icon_color(k), fit_mode="contain"))
            b.bind(on_release=lambda w, kk=k: self.toggle_filter(kk))
            strip.add_widget(b)
        dsv.add_widget(strip)
        dock_box.add_widget(dsv)
        if self.filter:
            dock_box.add_widget(lbl(", ".join(matches), 13, True, (.84, .16, .22, 1), height=dp(18), halign="center"))
        root.add_widget(dock_box)
        self.dock_box = dock_box
        self.cal_root = root
        return root

    def tap_day(self, iso):
        """First tap selects the day (its plans show under the grid); tapping it again opens the editor."""
        if iso == self.sel_iso:
            self.open_day(iso)
        else:
            self.sel_iso = iso
            self.refresh()

    def make_day_tasks(self, iso):
        """The empty space under the square grid: the selected day's plans."""
        d = dt.date.fromisoformat(iso)
        plans = self.store.plans_on(iso)
        box = vbox(6)
        wd = core.WEEKDAYS["fa" if self.lang == "fa" else "en"]
        idx = (d.weekday() + 2) % 7 if self.lang == "fa" else d.weekday()
        h = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
        col = BoxLayout(orientation="vertical")
        col.add_widget(lbl("%s · %s" % (wd[idx], core.fmt_date(d, self.lang, False)), 16, True))
        col.add_widget(lbl(tr("plans_n", len(plans)) if plans else tr("no_plans"), 11, color=self.th["muted"]))
        h.add_widget(col)
        h.add_widget(icon_btn("ui_plus", self.th["on_strong"], 38, bg=self.th["strong"], border=self.th["strong"],
                              on_release=lambda: self.open_day(iso)))
        box.add_widget(h)
        for p in plans:
            box.add_widget(self.task_row(p, iso))
        return box

    def task_row(self, p, iso):
        k = icon_of(p)
        done = bool(p.get("done"))
        c = CardBtn(size_hint_y=None, height=dp(48), padding=dp(6), spacing=dp(8), radius=10)
        c.add_widget(icon_btn("ui_check", self.th["on_strong"] if done else self.th["surface"], 32,
                              bg=self.th["strong"] if done else self.th["surface"],
                              border=self.th["strong"] if done else self.th["line"],
                              on_release=lambda: self.toggle_plan(p), pad=5))
        c.add_widget(Image(source=icon_src(k), color=icon_color(k), size_hint=(None, 1), width=dp(24), fit_mode="contain"))
        mid = BoxLayout(orientation="vertical")
        mid.add_widget(lbl(p["title"], 14, True, self.th["muted"] if done else self.th["ink"]))
        meta = " · ".join(x for x in (dg(p.get("time") or ""), p.get("note") or "") if x)
        if meta:
            mid.add_widget(lbl(meta, 11, color=self.th["muted"]))
        c.add_widget(mid)
        c.bind(on_release=lambda *_: self.open_day(iso))
        return c

    def toggle_plan(self, p):
        p["done"] = not p.get("done")
        self.store.save()
        self.refresh()

    def toggle_filter(self, k):
        self.filter = None if self.filter == k else k
        self.refresh()

    def on_root_touch(self, widget, touch):
        """A tap on empty space (not a day, not the icon dock) clears an active filter."""
        if self.filter and self.tab == "cal" and not self.modals:
            for c in self.grid.children:
                if isinstance(c, DayCell) and c.collide_point(*touch.pos):
                    return False
            if self.dock_box.collide_point(*touch.pos):
                return False
            tb = getattr(self, "tasks_box", None)
            if tb is not None and tb.parent is not None and tb.collide_point(*touch.pos):
                return False
            Clock.schedule_once(lambda *_: self.clear_filter(), 0)
        return False

    def clear_filter(self):
        if self.filter:
            self.filter = None
            self.refresh()

    # ---------------------------------------------------------------- day popup
    def open_day(self, iso):
        DayPopup(iso).open()

    # ---------------------------------------------------------------- goals
    def make_goals(self):
        root = Card(orientation="vertical", padding=dp(10), spacing=dp(8))
        head = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        head.add_widget(lbl(tr("goals_title"), 19, True))
        head.add_widget(text_btn("+ " + tr("add_goal"), True, lambda: self.goal_form(None), size_hint_x=None, width=dp(140)))
        root.add_widget(head)
        lst = vbox(8)
        goals = self.D["goals"]
        if not goals:
            lst.add_widget(lbl(tr("no_goals"), 14, color=self.th["muted"], height=dp(40)))
        for g in goals:
            lst.add_widget(self.goal_card(g))
        root.add_widget(v_scroll(lst))
        return root

    def goal_card(self, g):
        target = float(g.get("target") or 0)
        cur = float(g.get("current") or 0)
        pct = 0 if target <= 0 else max(0, min(100, round(cur / target * 100)))
        c = Card(orientation="vertical", padding=dp(10), spacing=dp(6), size_hint_y=None, height=dp(132), radius=10)
        h = BoxLayout(size_hint_y=None, height=dp(26))
        h.add_widget(lbl(g["name"], 16, True))
        h.add_widget(lbl(dg("%d%%" % pct), 16, True, size_hint_x=None, width=dp(60), halign="right"))
        c.add_widget(h)
        c.add_widget(Bar(pct))
        f = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        ti = tinput(text=("%g" % cur), numeric=True, height=44, size_hint_x=None, width=dp(86))

        def commit(*_):
            try:
                g["current"] = float(ti.text or 0)
            except ValueError:
                return
            self.store.save()
            self.refresh()
        ti.bind(on_text_validate=commit, focus=lambda w, v: (not v) and commit())
        f.add_widget(ti)
        f.add_widget(lbl("/ %s %s" % (dg("%g" % target), g.get("unit", "")), 14, color=self.th["muted"]))
        f.add_widget(icon_btn("ui_edit", size=40, on_release=lambda: self.goal_form(g)))
        key = "g" + g["id"]
        d = icon_btn("ui_trash", size=40, on_release=lambda: self.del_goal(g))
        f.add_widget(d)
        c.add_widget(f)
        return c

    def del_goal(self, g):
        if self.arm("g" + g["id"]):
            self.D["goals"] = [x for x in self.D["goals"] if x["id"] != g["id"]]
            self.store.save()
            self.refresh()
        else:
            Toast.show(tr("sure"))

    def goal_form(self, g):
        m = Dim(size_hint=(.94, None), height=dp(430))
        c = Card(orientation="vertical", padding=dp(14), spacing=dp(8))
        c.add_widget(lbl(tr("edit_goal") if g else tr("add_goal"), 18, True, height=dp(32)))
        n = tinput(tr("goal_name"), g["name"] if g else "")
        t = tinput(tr("target"), ("%g" % g["target"]) if g else "", numeric=True)
        u = tinput(tr("unit"), g.get("unit", "") if g else "")
        cu = tinput(tr("current"), ("%g" % g["current"]) if g else "0", numeric=True)
        for w in (n, t, u, cu):
            c.add_widget(w)

        def save():
            try:
                tv, cv = float(t.text), float(cu.text or 0)
            except ValueError:
                Toast.show(tr("bad_num"))
                return
            if not n.text.strip() or tv <= 0:
                Toast.show(tr("need_title"))
                return
            if g:
                g.update(name=n.text.strip(), target=tv, unit=u.text.strip(), current=cv)
            else:
                self.D["goals"].append(dict(id=core.uid(), name=n.text.strip(), target=tv, unit=u.text.strip(), current=cv))
            self.store.save()
            m.dismiss()
            self.refresh()
        c.add_widget(Widget())
        r = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        r.add_widget(text_btn(tr("cancel"), False, m.dismiss))
        r.add_widget(text_btn(tr("save"), True, save))
        c.add_widget(r)
        m.add_widget(c)
        m.open()

    # ---------------------------------------------------------------- finance
    def make_finance(self):
        root = Card(orientation="vertical", padding=dp(10), spacing=dp(8))
        head = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        head.add_widget(lbl(tr("fin_title"), 19, True))
        head.add_widget(icon_btn("ui_plus", self.th["on_strong"], 40, bg=self.th["strong"], border=self.th["strong"],
                                 on_release=lambda: self.tx_form(None)))
        root.add_widget(head)
        body = vbox(8)
        t = core.today()
        tiso = t.isoformat()
        tt = core.Store.totals(self.store.tx_in_range(tiso, (t + dt.timedelta(days=1)).isoformat()))
        body.add_widget(lbl("%s  %s" % (tr("today"), core.fmt_date(t, self.lang, False)), 13, True, self.th["muted"], height=dp(20)))
        row = BoxLayout(size_hint_y=None, height=dp(64), spacing=dp(6))
        for kind, key, val in (("dincome", "deposits", tt["income"]), ("dwithdraw", "withdrawals", tt["withdraw"]),
                               ("dpurchase", "purchases", tt["purchase"])):
            row.add_widget(self.tile(tr(key), val, kind, tiso))
        body.add_widget(row)

        bar = CardBtn(bg=self.th["soft"], radius=10, size_hint_y=None, height=dp(44), padding=(dp(12), 0))
        bar.add_widget(lbl("%s · %s" % (tr("monthly"), core.month_name(self.vy, self.vm, self.lang)), 15, True))
        bar.add_widget(Image(source=icon_src("ui_up" if self.month_open else "ui_down"), color=self.th["ink"],
                             size_hint=(None, 1), width=dp(22), fit_mode="contain"))
        bar.bind(on_release=lambda *_: self.toggle_month())
        body.add_widget(bar)

        a, b = self.month_range()
        mx = self.store.tx_in_range(a, b)
        tot = core.Store.totals(mx)
        if self.month_open:
            mk = core.month_key(self.vy, self.vm, self.lang)
            spent = tot["withdraw"] + tot["purchase"]
            row2 = BoxLayout(size_hint_y=None, height=dp(64), spacing=dp(6))
            row2.add_widget(self.tile(tr("income"), tot["income"], "income", mk))
            row2.add_widget(self.tile(tr("spent"), spent, "spent", mk))
            row2.add_widget(self.tile(tr("saving"), tot["saving"], "saving", mk))
            body.add_widget(row2)
            body.add_widget(AllocBar(tot["income"], spent, tot["saving"]))
            body.add_widget(lbl("%s  %s" % (tr("balance"), core.money(tot["income"] - spent - tot["saving"], self.cur(), self.lang)),
                                14, True, height=dp(24)))

        if not mx:
            body.add_widget(lbl(tr("no_tx"), 14, color=self.th["muted"], height=dp(36)))
        for x in sorted(mx, key=lambda x: x["date"], reverse=True):
            body.add_widget(self.tx_row(x))
        root.add_widget(v_scroll(body))
        return root

    def toggle_month(self):
        self.month_open = not self.month_open
        self.refresh()

    def tile(self, title, value, kind, base):
        colors = {"income": "#1c7a46", "dincome": "#1c7a46", "withdraw": "#b5472f", "dwithdraw": "#b5472f",
                  "purchase": "#a8620d", "dpurchase": "#a8620d", "spent": "#b5472f", "saving": "#2f6fb0"}
        t = CardBtn(bg=self.th["soft"], radius=10, orientation="vertical", padding=dp(8), spacing=dp(2))
        t.add_widget(lbl(title, 11, True, self.th["muted"], height=dp(16)))
        t.add_widget(lbl(core.money(value, self.cur(), self.lang), 16, True, get_color_from_hex(colors.get(kind, "#1c7a46"))))
        t.bind(on_release=lambda *_: NotePopup(base + "|" + kind, title, core.money(value, self.cur(), self.lang)).open())
        return t

    def tx_row(self, x):
        sign = {"income": "+", "withdraw": "−", "purchase": "−", "expense": "−", "saving": "→"}[x["type"]]
        col = {"income": "#1c7a46", "withdraw": "#b5472f", "purchase": "#a8620d", "expense": "#a8620d", "saving": "#2f6fb0"}[x["type"]]
        c = Card(size_hint_y=None, height=dp(56), padding=dp(8), spacing=dp(6), radius=10)
        c.add_widget(Label(text=sign, font_size=sp(18), bold=True, color=get_color_from_hex(col), size_hint_x=None, width=dp(22)))
        mid = BoxLayout(orientation="vertical")
        mid.add_widget(lbl(x["desc"], 14, True))
        d = dt.date.fromisoformat(x["date"])
        kind = "purchase" if x["type"] == "expense" else x["type"]
        mid.add_widget(lbl("%s · %s" % (core.fmt_date(d, self.lang, False), tr(kind)), 11, color=self.th["muted"]))
        c.add_widget(mid)
        c.add_widget(lbl(core.money(x["amount"], self.cur(), self.lang), 14, True, get_color_from_hex(col),
                         size_hint_x=None, width=dp(84), halign="right"))
        c.add_widget(icon_btn("ui_edit", size=36, on_release=lambda: self.tx_form(x)))
        c.add_widget(icon_btn("ui_trash", size=36, on_release=lambda: self.del_tx(x)))
        return c

    def del_tx(self, x):
        if self.arm("t" + x["id"]):
            self.D["tx"] = [y for y in self.D["tx"] if y["id"] != x["id"]]
            self.store.save()
            self.refresh()
        else:
            Toast.show(tr("sure"))

    def tx_form(self, x):
        m = Dim(size_hint=(.94, None), height=dp(470))
        c = Card(orientation="vertical", padding=dp(14), spacing=dp(8))
        c.add_widget(lbl(tr("edit_tx") if x else tr("add_tx"), 18, True, height=dp(32)))
        d = tinput(tr("desc"), x["desc"] if x else "")
        a = tinput(tr("amount"), ("%g" % x["amount"]) if x else "", numeric=True)
        names = [("income", tr("income")), ("withdraw", tr("withdraw")), ("purchase", tr("purchase")), ("saving", tr("saving"))]
        cur_type = ("purchase" if x and x["type"] == "expense" else x["type"]) if x else "purchase"
        sp_ = Spinner(text=fx(dict(names)[cur_type]), values=[fx(n) for _, n in names], size_hint_y=None, height=dp(44),
                      background_normal="", background_color=self.th["surface"], color=self.th["ink"], font_size=sp(15))
        dt_in = tinput(tr("date_hint"), date_text(dt.date.fromisoformat(x["date"]) if x else core.today(), self.lang))
        for w in (d, a, sp_, dt_in):
            c.add_widget(w)

        def save():
            try:
                amt = float(a.text)
            except ValueError:
                Toast.show(tr("bad_num"))
                return
            day = parse_date(dt_in.text, self.lang)
            if day is None:
                Toast.show(tr("bad_date"))
                return
            if not d.text.strip():
                Toast.show(tr("need_title"))
                return
            typ = [k for k, n in names if fx(n) == sp_.text][0]
            if x:
                x.update(desc=d.text.strip(), amount=amt, type=typ, date=day.isoformat())
            else:
                self.D["tx"].append(dict(id=core.uid(), desc=d.text.strip(), amount=amt, type=typ, date=day.isoformat()))
            self.store.save()
            m.dismiss()
            self.refresh()
        c.add_widget(Widget())
        r = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        r.add_widget(text_btn(tr("cancel"), False, m.dismiss))
        r.add_widget(text_btn(tr("save"), True, save))
        c.add_widget(r)
        m.add_widget(c)
        m.open()

    # ---------------------------------------------------------------- settings
    def open_settings(self):
        m = Dim(size_hint=(.94, None), height=dp(520))
        c = Card(orientation="vertical", padding=dp(14), spacing=dp(10))
        head = BoxLayout(size_hint_y=None, height=dp(36))
        head.add_widget(lbl(tr("settings"), 18, True))
        head.add_widget(icon_btn("ui_close", size=36, on_release=m.dismiss))
        c.add_widget(head)

        c.add_widget(lbl(tr("language"), 12, True, self.th["muted"], height=dp(18)))
        sp_ = Spinner(text=dict(LANG_NAMES)[self.lang], values=[n for _, n in LANG_NAMES], size_hint_y=None, height=dp(44),
                      background_normal="", background_color=self.th["surface"], color=self.th["ink"], font_size=sp(15))

        def set_lang(inst, val):
            code = [k for k, n in LANG_NAMES if n == val][0]
            if code != self.lang:
                self.lang = code
                self.store.settings["lang"] = code
                self.store.save_settings()
                self.vy, self.vm = core.view_of(core.today(), code)
                self.filter = None
                self.sel_iso = None
                m.dismiss()
                self.rebuild()
        sp_.bind(text=set_lang)
        c.add_widget(sp_)

        row = BoxLayout(size_hint_y=None, height=dp(44))
        row.add_widget(lbl(tr("dark"), 15))
        sw = Switch(active=self.store.settings["dark"], size_hint_x=None, width=dp(80))

        def set_dark(inst, v):
            self.store.settings["dark"] = bool(v)
            self.store.save_settings()
            m.dismiss()
            self.rebuild()
            Clock.schedule_once(lambda *_: self.open_settings(), .1)
        sw.bind(active=set_dark)
        row.add_widget(sw)
        c.add_widget(row)

        c.add_widget(lbl(tr("color"), 12, True, self.th["muted"], height=dp(18)))
        c.add_widget(HueStrip())
        sl = Slider(min=0, max=360, value=self.store.settings["hue"], size_hint_y=None, height=dp(40), cursor_size=(dp(26), dp(26)))

        def set_hue(inst, v):
            self.store.settings["hue"] = int(v)
        sl.bind(value=set_hue)

        def hue_done(w, touch):
            if w.collide_point(*touch.pos) or touch.grab_current is w:
                self.store.save_settings()
                m.dismiss()
                self.rebuild()
                Clock.schedule_once(lambda *_: self.open_settings(), .1)
            return False
        sl.bind(on_touch_up=hue_done)
        c.add_widget(sl)

        c.add_widget(lbl(tr("currency"), 12, True, self.th["muted"], height=dp(18)))
        cs = Spinner(text=self.cur(), values=["$", "€", "£", "﷼", "₺", "AED"], size_hint_y=None, height=dp(44),
                     background_normal="", background_color=self.th["surface"], color=self.th["ink"], font_size=sp(15))

        def set_cur(inst, v):
            self.store.settings["currency"] = v
            self.store.save_settings()
            self.refresh()
        cs.bind(text=set_cur)
        c.add_widget(cs)

        def restore():
            if self.arm("restore"):
                self.store.restore_sample()
                m.dismiss()
                self.rebuild()
            else:
                Toast.show(tr("sure"))
        c.add_widget(Widget())
        c.add_widget(text_btn(tr("restore"), False, restore))
        m.add_widget(c)
        m.open()


class HueStrip(Widget):
    def __init__(self, **kw):
        super().__init__(size_hint_y=None, height=dp(14), **kw)
        self.bind(pos=self._u, size=self._u)
        self._u()

    def _u(self, *a):
        import colorsys
        self.canvas.clear()
        n = 36
        w = self.width / n
        with self.canvas:
            for i in range(n):
                Color(*colorsys.hls_to_rgb(i / float(n), .5, .8))
                Rectangle(pos=(self.x + i * w, self.y), size=(w + 1, self.height))


class AllocBar(Widget):
    def __init__(self, inc, spent, sav, **kw):
        super().__init__(size_hint_y=None, height=dp(10), **kw)
        base = max(inc, spent + sav, 1.0)
        self.parts = [(spent / base, get_color_from_hex("#b5472f")), (sav / base, get_color_from_hex("#2f6fb0"))]
        self.bind(pos=self._u, size=self._u)

    def _u(self, *a):
        self.canvas.clear()
        with self.canvas:
            Color(*app().th["soft"])
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(5)])
            x = self.x
            for frac, col in self.parts:
                w = self.width * max(0, min(1, frac))
                if w > 0:
                    Color(*col)
                    Rectangle(pos=(x, self.y), size=(w, self.height))
                    x += w


class Toast(Label):
    """Tiny message at the bottom of the window."""
    _cur = None

    @classmethod
    def show(cls, text):
        if cls._cur:
            Window.remove_widget(cls._cur)
        t = Label(text=fx(text), size_hint=(None, None), color=(1, 1, 1, 1), font_size=sp(14),
                  padding=(dp(14), dp(10)))
        t.texture_update()
        t.size = (t.texture_size[0] + dp(28), t.texture_size[1] + dp(20))
        t.pos = ((Window.width - t.width) / 2, dp(90))
        with t.canvas.before:
            Color(.1, .1, .1, .9)
            RoundedRectangle(pos=t.pos, size=t.size, radius=[dp(12)])
        Window.add_widget(t)
        cls._cur = t
        Clock.schedule_once(lambda *_: (Window.remove_widget(t) if t.parent else None), 1.6)


# ------------------------------------------------------------------ day popup
class DayPopup(Dim):
    def __init__(self, iso, **kw):
        super().__init__(size_hint=(.96, .92), **kw)
        self.iso = iso
        self.editing = None
        self.build_ui()

    def build_ui(self):
        a = app()
        self.clear_widgets()
        d = dt.date.fromisoformat(self.iso)
        root = Card(orientation="vertical", padding=dp(12), spacing=dp(8), radius=16)
        head = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
        wd = core.WEEKDAYS["fa" if a.lang == "fa" else "en"]
        idx = (d.weekday() + 2) % 7 if a.lang == "fa" else d.weekday()
        head.add_widget(lbl("%s · %s" % (wd[idx], core.fmt_date(d, a.lang)), 18, True))
        head.add_widget(icon_btn("ui_close", size=38, on_release=self.dismiss))
        root.add_widget(head)

        # importance stars
        lvl = a.D["marks"].get(self.iso, 0)
        srow = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(4))
        for i in (1, 2, 3):
            on = lvl >= i
            srow.add_widget(icon_btn("ui_star_fill" if on else "ui_star", (.96, .71, 0, 1) if on else a.th["muted"], 38,
                                     bg=a.th["surface"], border=a.th["line"], on_release=lambda i=i: self.set_star(i)))
        srow.add_widget(Widget())
        root.add_widget(srow)

        lst = vbox(6)
        plans = a.store.plans_on(self.iso)
        if not plans:
            lst.add_widget(lbl(tr("no_plans"), 14, color=a.th["muted"], height=dp(34)))
        for p in plans:
            lst.add_widget(self.plan_row(p))
        root.add_widget(v_scroll(lst))

        # form
        form = Card(orientation="vertical", padding=dp(8), spacing=dp(6), size_hint_y=None, height=dp(206),
                    bg=a.th["soft"], radius=12)
        p = self.editing
        self.f_title = tinput(tr("title_ph"), p["title"] if p else "")
        r = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        self.f_time = tinput(tr("time_ph"), p.get("time", "") if p else "", size_hint_x=.45)
        r.add_widget(self.f_time)
        r.add_widget(Widget())
        form.add_widget(self.f_title)
        form.add_widget(r)
        self.f_note = tinput(tr("note_ph"), p.get("note", "") if p else "")
        form.add_widget(self.f_note)
        b = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        if p:
            b.add_widget(text_btn(tr("cancel"), False, self.cancel_edit))
        b.add_widget(text_btn(tr("edit_plan") if p else tr("add_plan"), True, self.save_plan))
        form.add_widget(b)
        root.add_widget(form)
        self.add_widget(root)

    def set_star(self, i):
        a = app()
        cur = a.D["marks"].get(self.iso, 0)
        new = 0 if cur == i else i
        if new:
            a.D["marks"][self.iso] = new
        else:
            a.D["marks"].pop(self.iso, None)
        a.store.save()
        self.build_ui()
        a.refresh()

    def plan_row(self, p):
        a = app()
        k = icon_of(p)
        c = Card(size_hint_y=None, height=dp(60), padding=dp(6), spacing=dp(6), radius=10)
        chk = icon_btn("ui_check", a.th["on_strong"] if p.get("done") else a.th["surface"], 34,
                       bg=a.th["strong"] if p.get("done") else a.th["surface"],
                       border=a.th["strong"] if p.get("done") else a.th["line"], on_release=lambda: self.toggle(p), pad=5)
        c.add_widget(chk)
        c.add_widget(Image(source=icon_src(k), color=icon_color(k), size_hint=(None, 1), width=dp(28), fit_mode="contain"))
        mid = BoxLayout(orientation="vertical")
        title = p["title"] if not p.get("done") else p["title"]
        mid.add_widget(lbl(title, 15, True, a.th["muted"] if p.get("done") else a.th["ink"]))
        meta = " · ".join(x for x in (dg(p.get("time") or ""), p.get("note") or "") if x)
        if meta:
            mid.add_widget(lbl(meta, 11, color=a.th["muted"]))
        c.add_widget(mid)
        c.add_widget(icon_btn("ui_edit", size=36, on_release=lambda: self.start_edit(p)))
        c.add_widget(icon_btn("ui_trash", size=36, on_release=lambda: self.delete(p)))
        return c

    def toggle(self, p):
        p["done"] = not p.get("done")
        app().store.save()
        self.build_ui()
        app().refresh()

    def start_edit(self, p):
        self.editing = p
        self.build_ui()

    def cancel_edit(self):
        self.editing = None
        self.build_ui()

    def delete(self, p):
        a = app()
        if a.arm("p" + p["id"]):
            a.D["plans"] = [x for x in a.D["plans"] if x["id"] != p["id"]]
            a.store.save()
            self.editing = None
            self.build_ui()
            a.refresh()
        else:
            Toast.show(tr("sure"))

    def save_plan(self):
        a = app()
        title = self.f_title.text.strip()
        if not title:
            Toast.show(tr("need_title"))
            return
        tm = self.f_time.text.translate(ASCII_DIGITS).strip()
        if tm and not re.fullmatch(r"\d{1,2}:\d{2}", tm):
            tm = ""
        if tm:
            h, mnt = tm.split(":")
            tm = "%02d:%s" % (min(23, int(h)), mnt)
        note = self.f_note.text.strip()
        if self.editing:
            self.editing.update(title=title, time=tm, note=note)
        else:
            a.D["plans"].append(dict(id=core.uid(), date=self.iso, time=tm, title=title, note=note, done=False))
        a.store.save()
        self.editing = None
        self.build_ui()
        a.refresh()


# ------------------------------------------------------------------ notes popup (finance tiles)
class NotePopup(Dim):
    def __init__(self, key, title, amount, **kw):
        super().__init__(size_hint=(.94, None), height=dp(420), **kw)
        a = app()
        self.key = key
        self._t = None
        c = Card(orientation="vertical", padding=dp(12), spacing=dp(8), radius=14)
        head = BoxLayout(size_hint_y=None, height=dp(52))
        col = BoxLayout(orientation="vertical")
        col.add_widget(lbl(title, 15, True, height=dp(22)))
        col.add_widget(lbl(amount, 18, True, a.th["strong"]))
        head.add_widget(col)
        head.add_widget(icon_btn("ui_close", size=36, on_release=self.close_save))
        c.add_widget(head)
        self.ti = TextInput(text=a.D["notes"].get(key, ""), hint_text=fx(tr("note_ph2")), multiline=True, font_size=sp(16),
                            padding=(dp(10), dp(10)), background_normal="", background_active="",
                            background_color=a.th["surface"], foreground_color=a.th["ink"], hint_text_color=a.th["muted"],
                            cursor_color=a.th["strong"], halign="right" if a.lang == "fa" else "left")
        self.ti.bind(text=self.on_text)
        c.add_widget(self.ti)
        foot = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        self.stat = lbl("", 12, True, a.th["muted"])
        foot.add_widget(self.stat)
        foot.add_widget(text_btn(tr("save"), True, self.save_now, height=38, size_hint_x=None, width=dp(100)))
        c.add_widget(foot)
        self.add_widget(c)
        # the popup grows a little as text gets longer (up to 80% of the screen)
        self.ti.bind(minimum_height=self.grow)

    def grow(self, *a):
        want = dp(160) + min(self.ti.minimum_height, Window.height * .8 - dp(180))
        self.height = max(dp(320), min(Window.height * .9, want))

    def on_text(self, *a):
        self.stat.text = ""
        if self._t:
            self._t.cancel()
        self._t = Clock.schedule_once(lambda *_: self.save_now(), .6)         # autosave

    def save_now(self, *a):
        if self._t:
            self._t.cancel()
        a_ = app()
        txt = self.ti.text
        if txt.strip():
            a_.D["notes"][self.key] = txt
        else:
            a_.D["notes"].pop(self.key, None)
        ok = a_.store.save()
        now = dt.datetime.now()
        self.stat.text = fx(("✓ %s %s" % (tr("saved"), dg(now.strftime("%H:%M")))) if ok else tr("save_fail"))
        self.stat.color = a_.th["strong"] if ok else (.7, .2, .2, 1)

    def close_save(self, *a):
        self.save_now()
        self.dismiss()


if __name__ == "__main__":
    MioApp().run()
