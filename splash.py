"""لودینگ تمام‌صفحهٔ پزشکی هنگام شروع برنامه (قرص + نوار ضربان قلب)."""
import os

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.graphics import Color, Line, Rectangle
from kivy.metrics import dp, sp
from kivy.properties import NumericProperty
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image

from widgets import FaLabel

_HERE = os.path.dirname(os.path.abspath(__file__))
RED = (200 / 255., 30 / 255., 45 / 255., 1)

# نقاط نوار ضربان (x و y بین ۰ تا ۱)
_ECG = [(0.0, .5), (.34, .5), (.40, .62), (.46, .40), (.52, 1.0), (.60, 0.0),
        (.66, .5), (1.0, .5)]


class MedSplash(FloatLayout):
    progress = NumericProperty(0)

    def __init__(self, on_done=None, duration=2.4, **kw):
        super().__init__(**kw)
        self.on_done = on_done
        self.duration = duration
        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        with self.canvas:
            Color(*RED)
            self._ecg = Line(points=[], width=dp(2.4), cap='round', joint='round')

        self.pill = Image(source=os.path.join(_HERE, 'assets', 'pill.png'),
                          size_hint=(None, None), allow_stretch=True, keep_ratio=True)
        self.add_widget(self.pill)
        self.lbl = FaLabel(ftext='در حال بارگذاری…', halign='center', font_size=sp(16),
                           color=RED, size_hint=(1, None), height=dp(36))
        self.add_widget(self.lbl)

        self.bind(pos=self._layout, size=self._layout, progress=self._draw_ecg)
        self._layout()

        # اجرای انیمیشن‌ها و بستن خودکار
        a = Animation(progress=1, duration=self.duration * .8, t='in_out_quad')
        a.start(self)
        p = (Animation(opacity=.35, duration=.5) + Animation(opacity=1, duration=.5))
        p.repeat = True
        p.start(self.pill)
        Clock.schedule_once(self._finish, self.duration)

    def _layout(self, *_):
        self._bg.pos, self._bg.size = self.pos, self.size
        h = min(self.height * .30, dp(220))
        self.pill.size = (h * .45, h)
        self.pill.center = (self.center_x, self.y + self.height * .62)
        self.lbl.y = self.y + self.height * .22
        self.lbl.x = self.x
        self._draw_ecg()

    def _draw_ecg(self, *_):
        w = min(self.width * .72, dp(420))
        ht = dp(70)
        x0 = self.center_x - w / 2.
        y0 = self.y + self.height * .38
        pts = []
        for x, y in _ECG:
            if x > self.progress:
                break
            pts += [x0 + x * w, y0 + (y - .5) * ht * 2]
        self._ecg.points = pts if len(pts) >= 4 else []

    def _finish(self, *_):
        fade = Animation(opacity=0, duration=.35)
        fade.bind(on_complete=self._remove)
        fade.start(self)

    def _remove(self, *_):
        if self.parent:
            self.parent.remove_widget(self)
        if self.on_done:
            self.on_done()

    def on_touch_down(self, touch):
        return True   # تا پایان لودینگ لمس به صفحهٔ زیرین نرسد

    def on_touch_move(self, touch):
        return True

    def on_touch_up(self, touch):
        return True
