"""یادآور دارو - Kivy / اندروید 14+"""
import os
import datetime as dt

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivy.graphics import Color, Rectangle
from kivy.utils import platform

import theme as T
import logic as L
import knowledge
from splash import Splash
from jalali import WEEKDAYS, fmt_dm, week_start
from rtl import fa
from widgets import (FaLabel, FaButton, FaParagraph, Cell, MedForm, StyleSwatch)

Window.softinput_mode = 'below_target'


def paint(widget, color):
    with widget.canvas.before:
        Color(*color)
        r = Rectangle(pos=widget.pos, size=widget.size)
    widget.bind(pos=lambda *_: setattr(r, 'pos', widget.pos),
                size=lambda *_: setattr(r, 'size', widget.size))


class MedTrackerApp(App):
    def build(self):
        self.title = 'Medication Reminder'
        Window.clearcolor = T.BG
        self.store = L.Store(os.path.join(self.user_data_dir, 'data.json'))
        self.store.load()
        if not self.store.meds:
            self.store.put(L.new_med(name=''))   # یک نمونهٔ بدون نام
        self.week = 0
        self._notified = set()

        root = BoxLayout(orientation='vertical')
        # نوار بالا (راست‌به‌چپ: ترتیب ویجت‌ها از چپ به راست)
        bar = BoxLayout(size_hint_y=None, height=dp(48), padding=(dp(8), dp(4)), spacing=dp(6))
        paint(bar, T.SURF)
        self.sw_hatch = StyleSwatch('hatch', self.store, self.set_off)
        self.sw_solid = StyleSwatch('solid', self.store, self.set_off)
        bar.add_widget(self.sw_solid)
        bar.add_widget(self.sw_hatch)
        bar.add_widget(FaButton(ftext='هفته بعد', size_hint_x=None, width=dp(78),
                                font_size=sp(12), on_release=lambda *_: self.move(1)))
        self.lbl_week = FaLabel(halign='center', font_size=sp(12))
        bar.add_widget(self.lbl_week)
        bar.add_widget(FaButton(ftext='هفته قبل', size_hint_x=None, width=dp(78),
                                font_size=sp(12), on_release=lambda *_: self.move(-1)))
        root.add_widget(bar)

        body = BoxLayout(spacing=dp(4), padding=dp(4))
        self.table_box = BoxLayout()
        self.list_box = BoxLayout(orientation='vertical', size_hint_x=None, spacing=dp(4))
        body.add_widget(self.table_box)       # جدول سمت چپ
        body.add_widget(self.list_box)        # فهرست داروها سمت راست
        root.add_widget(body)
        Window.bind(on_resize=lambda *_: self._size_list())
        self._size_list()
        self.refresh()
        # لودینگ تمام‌صفحه روی برنامه؛ پس از انیمیشن خودش حذف می‌شود
        wrapper = FloatLayout()
        wrapper.add_widget(root)
        self.splash = Splash()
        wrapper.add_widget(self.splash)
        Clock.schedule_once(lambda *_: self.splash.start(), 0)
        return wrapper

    def _size_list(self):
        self.list_box.width = max(dp(176), Window.width * 0.38)

    # ------------------------------------------------------------ نمایش
    def refresh(self):
        today = dt.date.today()
        ws = week_start(today) + dt.timedelta(days=7 * self.week)
        self.days = [ws + dt.timedelta(days=i) for i in range(7)]
        self.lbl_week.ftext = '%s تا %s' % (fmt_dm(self.days[0]), fmt_dm(self.days[6]))
        for s in (self.sw_hatch, self.sw_solid):
            s.draw()
        self.build_table(today)
        self.build_list()

    def build_table(self, today):
        self.table_box.clear_widgets()
        meds = self.store.meds
        cw, rh, hh, dw = dp(88), dp(66), dp(46), dp(70)
        n = len(meds)
        grid = GridLayout(cols=n + 1, size_hint=(None, None), spacing=0)
        grid.width = n * cw + dw
        grid.height = hh + 7 * rh
        grid.cols_minimum = {i: (cw if i < n else dw) for i in range(n + 1)}
        # RTL: ستون اول داروی اول و سمت راست؛ ستون روزها راست‌ترین
        order = list(reversed(meds))
        for m in order:
            h = FaLabel(ftext=m['name'] or '—', halign='center', size_hint=(None, None),
                        size=(cw, hh), font_size=sp(12), bold=True, max_lines=2)
            paint(h, T.SURF)
            grid.add_widget(h)
        corner = Widget(size_hint=(None, None), size=(dw, hh))
        paint(corner, T.SURF)
        grid.add_widget(corner)
        for d in self.days:
            for m in order:
                c = Cell(self, m, d, size_hint=(None, None), size=(cw, rh))
                grid.add_widget(c)
                c.redraw()
            lab = FaLabel(ftext='%s\n%s' % (WEEKDAYS[L.weekday_index(d)], fmt_dm(d)),
                          halign='center', size_hint=(None, None), size=(dw, rh),
                          font_size=sp(11), bold=(d == today))
            paint(lab, T.ACCENT if d == today else T.SURF)
            grid.add_widget(lab)
        sv = ScrollView(do_scroll_x=True, do_scroll_y=True, bar_width=dp(3))
        sv.add_widget(grid)
        self.table_box.add_widget(sv)
        sv.scroll_x = 1   # روزها سمت راست دیده شوند
        sv.scroll_y = 1

    def build_list(self):
        self.list_box.clear_widgets()
        sv = ScrollView(do_scroll_x=False)
        col = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(4))
        col.bind(minimum_height=col.setter('height'))
        for m in self.store.meds:
            col.add_widget(self.med_row(m))
        sv.add_widget(col)
        self.list_box.add_widget(sv)
        self.list_box.add_widget(FaButton(ftext='+ افزودن دارو', size_hint_y=None,
                                          height=dp(46), background_color=T.TAKEN,
                                          color=T.TAKEN_INK, bold=True,
                                          on_release=lambda *_: self.edit(None)))

    def med_row(self, m):
        row = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(2), padding=dp(2))
        paint(row, T.STOP if m.get('stopped') else T.SURF)
        light = bool(m.get('stopped'))
        # از چپ: مداد، سپس نام و مشخصات (سمت راست)
        row.add_widget(FaButton(ftext='✎', size_hint_x=None, width=dp(36), font_size=sp(18),
                                font_name='Roboto', background_color=T.SURF2,
                                on_release=lambda *_: self.edit(m['id'])))
        info = BoxLayout(orientation='vertical')
        name = FaButton(ftext=m['name'] or '—', halign='right', bold=True,
                        background_color=(0, 0, 0, 0), color=T.WHITE if light else T.INK,
                        on_release=lambda *_: self.open_info(m))
        name.bind(size=lambda w, s: setattr(w, 'text_size', (s[0] - dp(6), s[1])))
        info.add_widget(name)
        info.add_widget(FaLabel(ftext=L.summary(m), font_size=sp(10), size_hint_y=None,
                                height=dp(18), color=T.WHITE if light else T.MUTED))
        row.add_widget(info)
        return row

    # ------------------------------------------------------------ عملیات
    def move(self, d):
        self.week += d
        self.refresh()

    def set_off(self, style):
        self.store.settings['off'] = style
        self.store.save()
        self.refresh()

    def edit(self, mid):
        med = self.store.get(mid) if mid else L.new_med()
        MedForm(med, mid is None, self.save_med, self.delete_med, self.toggle_stop).open()

    def save_med(self, med):
        self.store.put(med)
        self.refresh()
        items = knowledge.find_interactions(self.store.meds)
        if items:
            self.show_text('هشدار تداخل دارویی', items)

    def delete_med(self, mid):
        self.store.remove(mid)
        self.refresh()

    def toggle_stop(self, mid):
        m = self.store.get(mid)
        if m:
            m['stopped'] = '' if m.get('stopped') else L.d2s(dt.date.today())
            self.store.put(m)
            self.refresh()

    def _modal(self, title, closable=True):
        mv = ModalView(size_hint=(.92, .8), background='', background_color=(0, 0, 0, 0),
                       overlay_color=(0, 0, 0, .45))
        box = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(8))
        paint(box, T.SURF)
        head = BoxLayout(size_hint_y=None, height=dp(36))
        head.add_widget(FaButton(ftext='بستن', size_hint_x=None, width=dp(70),
                                 on_release=lambda *_: mv.dismiss()))
        head.add_widget(FaLabel(ftext=title, font_size=sp(17), bold=True))
        box.add_widget(head)
        mv.add_widget(box)
        return mv, box

    def open_info(self, med):
        """پنجرهٔ اطلاعات دارو: عمداً خالی؛ با knowledge.fill_info پر می‌شود."""
        mv, box = self._modal(med['name'] or '—' if knowledge.SHOW_TITLE else '')
        body = BoxLayout(orientation='vertical', spacing=dp(6))
        box.add_widget(body)
        try:
            knowledge.fill_info(body, med, self)
        except Exception as e:  # خطای بانک اطلاعاتی نباید برنامه را ببندد
            body.add_widget(FaLabel(ftext='خطا در بارگذاری اطلاعات: %s' % e, color=T.STOP))
        mv.open()

    def show_text(self, title, items):
        mv, box = self._modal(title)
        sv = ScrollView(do_scroll_x=False)
        col = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(8))
        col.bind(minimum_height=col.setter('height'))
        for t in items:
            col.add_widget(FaParagraph(ftext=t))
        sv.add_widget(col)
        box.add_widget(sv)
        mv.open()

    # ------------------------------------------------------------ اعلان
    def on_start(self):
        if platform == 'android':
            try:
                from android.permissions import request_permissions
                request_permissions(['android.permission.POST_NOTIFICATIONS'])
            except Exception:
                pass
        Clock.schedule_interval(self._tick, 30)

    def _tick(self, _dt):
        now = dt.datetime.now()
        for m, slot, _t in L.due_list(self.store.meds, self.store.taken, now):
            key = (L.d2s(now.date()), m['id'], slot)
            if key in self._notified:
                continue
            self._notified.add(key)
            self.notify(m)

    def notify(self, m):
        # متن اعلان سیستمی را خود اندروید رسم می‌کند؛ پس بدون fa()
        try:
            from plyer import notification
            notification.notify(title='وقت مصرف دارو',
                                message='%s — %s' % (m['name'] or 'دارو', L.DOSE_LONG[m['dose']]),
                                app_name='یادآور دارو', timeout=10)
        except Exception:
            pass

    def on_pause(self):
        self.store.save()
        return True

    def on_stop(self):
        self.store.save()


if __name__ == '__main__':
    MedTrackerApp().run()
