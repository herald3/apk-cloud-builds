"""لودینگ تمام‌صفحهٔ پزشکی (نوار ضربان + قرص) که هنگام شروع برنامه نمایش داده می‌شود."""
import os

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.graphics import Color, Ellipse, Line, RoundedRectangle, Rectangle
from kivy.metrics import dp, sp
from kivy.properties import NumericProperty
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image

from widgets import FaLabel

TEAL = (14 / 255., 124 / 255., 134 / 255., 1)
WHITE = (1, 1, 1, 1)
_HERE = os.path.dirname(os.path.abspath(__file__))
# شکل یک ضربان: (نسبت افقی, نسبت ارتفاع)
_ECG = [(0, 0), (.30, 0), (.34, .25), (.38, 0), (.44, 0), (.47, -.35), (.50, 1),
        (.54, -.6), (.57, 0), (.66, 0), (.72, .35), (.78, 0), (1, 0)]


class Splash(FloatLayout):
    prog = NumericProperty(0)       # پیشرفت رسم نوار ضربان (۰ تا ۱)

    def __init__(self, min_time=2.2, **kw):
        super().__init__(**kw)
        self._min_time = min_time
        icon = os.path.join(_HERE, 'icon.png')
        with self.canvas.before:
            Color(*TEAL)
            self._bg = Rectangle()
        with self.canvas:
            Color(1, 1, 1, .25)
            self._ring = Ellipse()
            Color(*WHITE)
            self._card = Ellipse()
            Color(*WHITE)
            self._ecg = Line(width=dp(2.2), cap='round', joint='round')
        self.img = Image(source=icon if os.path.exists(icon) else '',
                         size_hint=(None, None), allow_stretch=True)
        self.add_widget(self.img)
        self.title = FaLabel(ftext='یادآور دارو', halign='center', color=WHITE,
                             font_size=sp(26), bold=True, size_hint=(1, None), height=dp(44))
        self.sub = FaLabel(ftext='در حال آماده‌سازی…', halign='center',
                           color=(1, 1, 1, .8), font_size=sp(14),
                           size_hint=(1, None), height=dp(30))
        self.add_widget(self.title)
        self.add_widget(self.sub)
        self.bind(pos=self._layout, size=self._layout, prog=self._layout)

    def _layout(self, *_):
        x, y, w, h = self.x, self.y, self.width, self.height
        self._bg.pos, self._bg.size = (x, y), (w, h)
        r = min(w, h) * 0.24
        cx, cy = x + w / 2., y + h * 0.60
        self._ring.pos = (cx - r - dp(6), cy - r - dp(6))
        self._ring.size = (2 * r + dp(12),) * 2
        self._card.pos, self._card.size = (cx - r, cy - r), (2 * r, 2 * r)
        s = r * 1.55
        self.img.size = (s, s)
        self.img.pos = (cx - s / 2., cy - s / 2.)
        self.title.pos = (x, y + h * 0.36)
        self.sub.pos = (x, y + h * 0.36 - dp(34))
        # نوار ضربان
        left, right = x + w * 0.13, x + w * 0.87
        y0, amp = y + h * 0.47, h * 0.045
        pts = []
        for fx, fy in _ECG:
            if fx > self.prog:
                break
            pts += [left + (right - left) * fx, y0 + fy * amp]
        if self.prog > 0 and pts:
            # نقطهٔ انتهایی دقیقاً روی prog
            for (ax, ay), (bx, by) in zip(_ECG, _ECG[1:]):
                if ax <= self.prog < bx:
                    t = (self.prog - ax) / (bx - ax)
                    pts += [left + (right - left) * self.prog,
                            y0 + (ay + (by - ay) * t) * amp]
                    break
        self._ecg.points = pts if len(pts) >= 4 else []

    def start(self, on_done=None):
        self._on_done = on_done
        anim = Animation(prog=1, duration=self._min_time * 0.85, t='linear')
        anim.start(self)
        Clock.schedule_once(self._fade, self._min_time)

    def _fade(self, *_):
        a = Animation(opacity=0, duration=.45)
        a.bind(on_complete=self._finish)
        a.start(self)

    def _finish(self, *_):
        if self.parent:
            self.parent.remove_widget(self)
        cb = getattr(self, '_on_done', None)
        if cb:
            cb()
