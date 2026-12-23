"""دفترچه دارو / Medication Notebook — Kivy، اندروید ۱۴+ (فارسی و English)"""
import datetime as dt
import math
import os
import time

from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle, RoundedRectangle, Line, PushMatrix, PopMatrix, Rotate
from kivy.metrics import dp, sp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.stacklayout import StackLayout
from kivy.uix.widget import Widget
from kivy.utils import platform

import i18n
import knowledge
import logic as L
import theme as T
import tones
from i18n import t, num
from jalali import week_start
from panels import (ListPanel, NoteCard, NotifSettings, open_info, vbox, hrow, stack, spacer,
                    auto_h)
from rtl import rl, stack_orient, font
from widgets import (FaLabel, FaParagraph, Btn, primary_btn, IconBtn, VTab, SwatchBtn, Cell,
                     paint, text_w, draw_text, blend, slot_grid)

Window.softinput_mode = 'below_target'
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')


class Loading(FloatLayout):
    """صفحهٔ لودینگ: حلقهٔ ۱۲ کپسول قرمز کمرنگ که پله‌پله می‌چرخد، بعد محو می‌شود."""

    def __init__(self, seconds=1.4, **kw):
        kw.setdefault('size_hint', (1, 1))
        super().__init__(**kw)
        with self.canvas.before:
            Color(*T.BG)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._u, size=self._u)
        side = dp(190)
        self.img = Image(source=os.path.join(ASSETS, 'loading.png'), size_hint=(None, None),
                         size=(side, side), pos_hint={'center_x': .5, 'center_y': .5},
                         fit_mode='contain', mipmap=True)
        with self.img.canvas.before:
            PushMatrix()
            self._rot = Rotate(angle=0, origin=self.img.center)
        with self.img.canvas.after:
            PopMatrix()
        self.img.bind(pos=self._o, size=self._o)
        self.add_widget(self.img)
        self._ev = Clock.schedule_interval(self._step, .085)
        Clock.schedule_once(self._finish, seconds)

    def _u(self, *_):
        self._bg.pos, self._bg.size = self.pos, self.size

    def _o(self, *_):
        self._rot.origin = self.img.center

    def _step(self, _dt):
        self._rot.angle = (self._rot.angle - 30) % 360     # ساعت‌گرد، ۱۲ گام

    def _finish(self, *_):
        a = Animation(opacity=0, duration=.3)
        a.bind(on_complete=lambda *_: self._remove())
        a.start(self)

    def _remove(self):
        self._ev.cancel()
        if self.parent:
            self.parent.remove_widget(self)

    def on_touch_down(self, touch):
        return True

    def on_touch_move(self, touch):
        return True

    def on_touch_up(self, touch):
        return True


class Scrim(Widget):
    def __init__(self, app, dim, **kw):
        super().__init__(**kw)
        self.app, self.dim = app, dim
        with self.canvas:
            Color(0, 0, 0, .45 if dim else 0)
            self._r = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._u, size=self._u)

    def _u(self, *_):
        self._r.pos, self._r.size = self.pos, self.size

    def on_touch_down(self, touch):
        if self.dim:
            self.app.close_drawer()
        return True

    def on_touch_move(self, touch):
        return True

    def on_touch_up(self, touch):
        return True


class DayHead(Widget):
    def __init__(self, app, day, **kw):
        super().__init__(**kw)
        self.app, self.day = app, day
        self.is_today = day == app.today
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *a):
        self.canvas.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        with self.canvas:
            Color(*(blend(T.SURF, T.TODAY, self.app.pulse) if self.is_today else T.SURF))
            Rectangle(pos=(x, y), size=(w, h))
            Color(*T.LINE)
            Line(rectangle=(x, y, w, h), width=1)
            if self.is_today:
                Color(*blend(T.LINE, T.TODAY_EDGE, self.app.pulse))
                Line(points=[x, y + h, x + w, y + h], width=dp(1.4))
                Line(points=[x, y, x + w, y], width=dp(1.4))
            draw_text(x + w / 2, y + h * .62, i18n.day_name(L.weekday_index(self.day)),
                      sp(12), w - dp(6), T.INK, True)
            draw_text(x + w / 2, y + h * .32, i18n.fmt_dm(self.day), sp(10.5), w - dp(6), T.MUTED)


class MedHead(ButtonBehavior, Widget):
    """نام دارو بالای ستون؛ لمس = پنجرهٔ اطلاعات دارو."""

    def __init__(self, app, med, **kw):
        super().__init__(**kw)
        self.app, self.med = app, med
        self.bind(pos=self.redraw, size=self.redraw, state=self.redraw)

    def redraw(self, *a):
        self.canvas.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        with self.canvas:
            Color(*(T.SURF2 if self.state == 'down' else T.SURF))
            Rectangle(pos=(x, y), size=(w, h))
            Color(*T.LINE)
            Line(rectangle=(x, y, w, h), width=1)
            draw_text(x + w / 2, y + h / 2, self.med['name'], sp(13), w - dp(10), T.INK, True)
            Color(*T.MUTED)
            Line(points=[x + dp(10), y + dp(7), x + w - dp(10), y + dp(7)], width=1,
                 dash_length=dp(2), dash_offset=dp(2))

    def on_release(self):
        self.app.open_info(self.med)


class GhostTable(Widget):
    """جدول محو و بی‌نام پشت صفحه، پیش از ثبت اولین دارو."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *a):
        self.canvas.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        if w < 10:
            return
        dw, hh = dp(74), dp(44)
        rh = min(dp(64), (h - hh) / 7)
        cw = (w - dw) / 3
        fa = i18n.LANG == 'fa'
        with self.canvas:
            for r in range(8):
                ry = y + h - hh - r * rh if r else y + h - hh
                rect_h = hh if r == 0 else rh
                top = y + h - (hh + (r - 1) * rh if r else 0)
                for c in range(4):
                    if c == 0:
                        cx = x + w - dw if fa else x
                        cwid = dw
                    else:
                        k = c - 1
                        cx = x + w - dw - (k + 1) * cw if fa else x + dw + k * cw
                        cwid = cw
                    Color(*(T.SURF if r == 0 or c == 0 else T.ACCENT))
                    Rectangle(pos=(cx + 1, top - rect_h + 1), size=(cwid - 2, rect_h - 2))
                    Color(*T.LINE)
                    Line(rectangle=(cx, top - rect_h, cwid, rect_h), width=1)


class LangSwitch(BoxLayout):
    """کادر وسط‌چین، از وسط نصف: English | فارسی"""

    def __init__(self, app, **kw):
        kw.setdefault('size_hint', (None, None))
        kw.setdefault('size', (dp(210), dp(36)))
        kw.setdefault('spacing', 0)
        super().__init__(**kw)
        paint(self, T.SURF, radius=dp(18), border=T.LINE_STRONG, bw=dp(1.3))
        for code, label in (('en', 'English'), ('fa', 'فارسی')):
            b = Btn(label, selected=(i18n.LANG == code), radius=dp(16), bold=True,
                    font_size=sp(13.5))
            b.bind(on_release=lambda _b, c=code: app.set_lang(c))
            self.add_widget(b)


class MedTrackerApp(App):
    def build(self):
        self.title = 'Medication Notebook'
        Window.clearcolor = T.BG
        self.store = L.Store(os.path.join(self.user_data_dir, 'data2.json'))
        self.store.load()
        i18n.set_lang(self.store.settings['lang'])
        self.now = dt.datetime.now()
        self.today = self.now.date()
        self.week = 0
        self.pulse = 0.0
        self.ui_open, self.ui_editing, self.ui_confirm = set(), None, None
        self.show_old = False
        self.drawer_open = False
        self.rung = set()
        self.cells = {}
        self.today_cells = []
        self.table_sv = None
        self._snd = None
        self.root_fl = FloatLayout()
        self.build_ui()
        self.root_fl.add_widget(Loading())
        Window.bind(on_keyboard=self._on_key, on_resize=lambda *_: self.on_resize())
        return self.root_fl

    # ------------------------------------------------------------ ساخت صفحه
    def build_ui(self):
        r = self.root_fl
        r.clear_widgets()
        self.panel = ListPanel(self)
        main = BoxLayout(orientation='vertical', padding=(dp(8), dp(4)), spacing=dp(6),
                         size_hint=(1, 1))
        self.main = main
        # نوار زبان
        lang = AnchorLayout(anchor_x='center', size_hint_y=None, height=dp(40))
        lang.add_widget(LangSwitch(self))
        main.add_widget(lang)
        # سربرگ
        titles = BoxLayout(orientation='vertical')
        titles.add_widget(FaLabel(ftext=t('app_title'), bold=True, font_size=sp(21)))
        self.lbl_today = FaLabel(ftext='', font_size=sp(12.5), color=T.MUTED, size_hint_y=None,
                                 height=dp(20))
        titles.add_widget(self.lbl_today)
        self.btn_alert = Btn('', fit=True, size_hint=(None, None), height=dp(38),
                             font_size=sp(13), pad=dp(12))
        self.btn_alert.bind(on_release=lambda *_: self.open_notif())
        main.add_widget(hrow([titles, self.btn_alert], height=dp(52)))
        # اعلان‌ها
        self.tray = vbox(spacing=dp(6))
        main.add_widget(self.tray)
        self.summary = stack([], spacing=dp(6))
        main.add_widget(self.summary)
        # ابزار هفته
        self.lbl_week = FaLabel(ftext='', halign='center', bold=True, font_size=sp(13))
        prev = Btn(t('prev_week'), size_hint=(None, None), size=(dp(92), dp(34)), font_size=sp(12))
        nxt = Btn(t('next_week'), size_hint=(None, None), size=(dp(92), dp(34)), font_size=sp(12))
        prev.bind(on_release=lambda *_: self.move_week(-1))
        nxt.bind(on_release=lambda *_: self.move_week(1))
        self.sw_hatch = SwatchBtn('hatch', size=(dp(30), dp(26)))
        self.sw_solid = SwatchBtn('solid', size=(dp(30), dp(26)))
        self.sw_hatch.bind(on_release=lambda *_: self.set_off('hatch'))
        self.sw_solid.bind(on_release=lambda *_: self.set_off('solid'))
        main.add_widget(hrow([prev, self.lbl_week, nxt, self.sw_hatch, self.sw_solid],
                             height=dp(38), spacing=dp(6)))
        # جدول + نوار عمودی
        self.table_holder = BoxLayout()
        self.tab = VTab(t('tab'), size_hint=(None, 1), width=dp(40))
        self.tab.bind(on_release=lambda *_: self.open_drawer())
        body = BoxLayout(spacing=dp(8))
        for w in rl([self.tab, self.table_holder]):
            body.add_widget(w)
        main.add_widget(body)
        self.legend = stack([], spacing=dp(4))
        main.add_widget(self.legend)
        main.add_widget(FaLabel(ftext=t('foot'), font_size=sp(10.5), color=T.MUTED,
                                size_hint_y=None, height=dp(18)))
        r.add_widget(main)
        self.overlay = FloatLayout(size_hint=(1, 1))
        r.add_widget(self.overlay)
        self.refresh_all()

    def refresh_all(self):
        self.refresh_header()
        self.refresh_table()
        self.refresh_legend()
        self.refresh_summary()
        self.refresh_tray()
        self.apply_mode()

    def on_resize(self):
        self.apply_mode()
        self.refresh_table()

    # ------------------------------------------------------------ سربرگ و خلاصه
    def refresh_header(self):
        on = self.store.settings['remind'] == 'on'
        self.btn_alert.ftext = t('alerts_on') if on else t('alerts_off')
        self.btn_alert.selected = on
        self.lbl_today.ftext = i18n.fmt_full(self.now.date())
        self.sw_hatch.selected = self.store.settings['off'] == 'hatch'
        self.sw_solid.selected = self.store.settings['off'] == 'solid'
        self.sw_hatch.draw()
        self.sw_solid.draw()

    def refresh_summary(self):
        self.summary.clear_widgets()
        total, done, late, nxt = L.day_summary(self.store.meds, self.store.taken, self.now)
        if not total:
            return
        pills = []
        if nxt:
            nm = (nxt['name'] + (', ' if i18n.LANG == 'en' else '، ')) if nxt['name'] else ''
            pills.append((t('next_dose', nm, i18n.fmt_time(nxt['time']), t(nxt['dose'] + '_l')), T.ACCENT))
        if late:
            pills.append((t('late_n', num(late)), (1, .93, .85, 1)))
        for txt, col in pills:
            p = FaLabel(ftext=txt, size_hint=(None, None), height=dp(28), font_size=sp(12),
                        halign='center', width=min(text_w(txt, sp(12)) + dp(20),
                                                   Window.width - dp(24)))
            paint(p, col, radius=dp(14), border=T.ACCENT_EDGE if col == T.ACCENT else T.LATE)
            self.summary.add_widget(p)

    def refresh_legend(self):
        self.legend.clear_widgets()
        items = [('taken', 'lg_taken'), ('open', 'lg_open'), ('late', 'lg_late'),
                 (self.store.settings['off'], 'lg_off')]
        if any(m['lmode'] == 'manual' and m['ldays'] for m in self.store.meds):
            items.append(('stop', 'lg_stop'))
        for kind, key in items:
            txt = t(key)
            row = BoxLayout(size_hint=(None, None), height=dp(24), spacing=dp(5))
            row.width = dp(26) + text_w(txt, sp(11)) + dp(14)
            for w in rl([SwatchBtn(kind, size=(dp(22), dp(18)), pos_hint={'center_y': .5}),
                         FaLabel(ftext=txt, font_size=sp(11), color=T.MUTED)]):
                row.add_widget(w)
            self.legend.add_widget(row)

    # ------------------------------------------------------------ اعلان‌ها (تری)
    def refresh_tray(self):
        tray = self.tray
        tray.clear_widgets()
        st = self.store.settings
        for txt in knowledge.find_interactions(self.store.meds):
            if txt in st.get('ack', []):
                continue
            card = vbox(padding=dp(8), spacing=dp(4))
            paint(card, (1, .93, .9, 1), radius=dp(10), border=T.STOP)
            card.add_widget(FaLabel(ftext=t('alert_title'), bold=True, color=T.STOP,
                                    size_hint_y=None, height=dp(22)))
            card.add_widget(FaParagraph(ftext=txt, font_size=sp(12.5)))
            ok = Btn(t('ack_btn'), fit=True, size_hint=(None, None), height=dp(32), font_size=sp(12))
            ok.bind(on_release=lambda *_, txt=txt: self.ack(txt))
            card.add_widget(hrow([ok, spacer()], height=dp(34)))
            tray.add_widget(card)
        if st['remind'] is None:
            card = vbox(padding=dp(8), spacing=dp(6))
            paint(card, T.ACCENT, radius=dp(10), border=T.ACCENT_EDGE)
            card.add_widget(FaParagraph(ftext=t('ask_title'), bold=True))
            go = primary_btn(t('ask_set'), fit=True, size_hint=(None, None), height=dp(36),
                             font_size=sp(13))
            no = Btn(t('ask_no'), fit=True, size_hint=(None, None), height=dp(36), font_size=sp(13))
            go.bind(on_release=lambda *_: self.open_notif())
            no.bind(on_release=lambda *_: self.dismiss_ask())
            card.add_widget(hrow([go, no, spacer()], height=dp(38)))
            tray.add_widget(card)
        if st['remind'] == 'on' and st['nMsg']:
            due = L.due_list(self.store.meds, self.store.taken, self.now)
            wide = st['nSize'] == 'wide'
            if due:
                notes = StackLayout(orientation=stack_orient(), size_hint_y=None, spacing=dp(6))
                auto_h(notes)
                for m, i, sl, key in due[:4]:
                    notes.add_widget(NoteCard(self, m, i, sl, key, wide))
                tray.add_widget(notes)
                hint = t('note_swipe')
                if len(due) > 4:
                    hint = t('note_more', num(len(due) - 4)) + hint
                tray.add_widget(FaLabel(ftext=hint, font_size=sp(11), color=T.MUTED,
                                        size_hint_y=None, height=dp(18)))

    def ack(self, txt):
        self.store.settings.setdefault('ack', []).append(txt)
        self.store.save()
        self.refresh_tray()

    def dismiss_ask(self):
        self.store.settings['remind'] = 'off'
        self.store.save()
        self.refresh_header()
        self.refresh_tray()

    def take_key(self, key):
        self.store.take_key(key)
        mid, iso, slot = key.split('|')
        c = self.cells.get((mid, iso))
        if c:
            c.redraw()
        self.refresh_summary()
        self.refresh_tray()

    # ------------------------------------------------------------ جدول
    def refresh_table(self):
        holder = self.table_holder
        keep = None
        if self.table_sv is not None and self.table_sv.parent is holder:
            keep = (self.table_sv.scroll_x, self.table_sv.scroll_y)
        holder.clear_widgets()
        self.cells, self.today_cells, self.table_sv = {}, [], None
        ws = week_start(self.today) + dt.timedelta(days=7 * self.week)
        days = [ws + dt.timedelta(days=i) for i in range(7)]
        self.lbl_week.ftext = '%s %s %s' % (i18n.fmt_dm(days[0]), t('to'), i18n.fmt_dm(days[6]))
        if not self.store.meds:
            g = GhostTable()
            g.opacity = .35
            holder.add_widget(g)
            return
        meds = [m for m in self.store.meds if any(L.listed(m, d) for d in days)]
        if not meds:
            holder.add_widget(FaLabel(ftext=t('no_meds_week'), halign='center', color=T.MUTED))
            return
        maxn = max(len(L.slots_for(m)) for m in meds)
        cols = slot_grid(maxn)
        rows = -(-maxn // cols)
        dw, hh = dp(74), dp(48)
        rh = dp(62) if rows == 1 else dp(100)
        avail = Window.width - dp(16) - dp(40) - dp(8) - dw
        cw = max({1: dp(92), 2: dp(106), 3: dp(128)}[cols], avail / len(meds))
        grid = GridLayout(cols=len(meds) + 1, size_hint=(None, None), spacing=0)
        grid.width = len(meds) * cw + dw
        grid.height = hh + 7 * rh

        def add_row(head, cells):
            for w in rl([head] + cells):
                grid.add_widget(w)
        corner = FaLabel(ftext=t('row_day'), halign='center', bold=True, size_hint=(None, None),
                         size=(dw, hh), font_size=sp(12))
        paint(corner, T.SURF)
        add_row(corner, [MedHead(self, m, size_hint=(None, None), size=(cw, hh)) for m in meds])
        for d in days:
            dh = DayHead(self, d, size_hint=(None, None), size=(dw, rh))
            cells = []
            for m in meds:
                c = Cell(self, m, d, size_hint=(None, None), size=(cw, rh))
                self.cells[(m['id'], L.d2s(d))] = c
                cells.append(c)
                if d == self.today:
                    self.today_cells.append(c)
            if d == self.today:
                self.today_cells.append(dh)
            add_row(dh, cells)
        sv = ScrollView(do_scroll_x=True, do_scroll_y=True, bar_width=dp(3),
                        scroll_type=['bars', 'content'])
        sv.add_widget(grid)
        holder.add_widget(sv)
        self.table_sv = sv
        sv.scroll_x, sv.scroll_y = keep if keep else ((1 if i18n.LANG == 'fa' else 0), 1)
        for c in self.cells.values():
            c.redraw()
        for c in self.today_cells:
            c.redraw()

    def on_slot(self, mid, iso, i):
        self.store.toggle(mid, iso, i)
        c = self.cells.get((mid, iso))
        if c:
            c.redraw()
        self.refresh_summary()
        self.refresh_tray()

    def move_week(self, d):
        self.week += d
        self.refresh_table()

    def set_off(self, style):
        self.store.settings['off'] = style
        self.store.save()
        self.refresh_header()
        self.refresh_legend()
        self.refresh_table()

    # ------------------------------------------------------------ پنل لیست
    def apply_mode(self):
        ov = self.overlay
        ov.clear_widgets()
        empty = not self.store.meds
        self.tab.opacity = 0 if empty else 1
        self.tab.disabled = empty
        if not (empty or self.drawer_open):
            return
        p = self.panel
        ov.add_widget(Scrim(self, dim=not empty))
        if p.parent:
            p.parent.remove_widget(p)
        if empty:
            p.size_hint = (None, None)
            p.width = min(dp(400), Window.width * .94)
            p.height = min(dp(320), Window.height * .62)
            p.pos_hint = {'center_x': .5, 'center_y': .52}
        else:
            p.size_hint = (None, 1)
            p.width = min(dp(380), Window.width * .92)
            p.pos_hint = {'right': 1, 'y': 0} if i18n.LANG == 'fa' else {'x': 0, 'y': 0}
        p.show_close(not empty)
        ov.add_widget(p)

    def open_drawer(self):
        self.drawer_open = True
        self.panel.rebuild()
        self.apply_mode()

    def close_drawer(self):
        self.drawer_open = False
        self.ui_editing = None
        self.apply_mode()

    def after_add(self):
        if len(self.store.meds) == 1:
            self.drawer_open = True
        self.panel.rebuild()
        self.apply_mode()
        self.refresh_table()
        self.refresh_legend()
        self.refresh_summary()
        self.refresh_tray()

    def after_delete(self):
        self.panel.rebuild()
        if not self.store.meds:
            self.drawer_open = False
        self.apply_mode()
        self.refresh_table()
        self.refresh_legend()
        self.refresh_summary()
        self.refresh_tray()

    # ------------------------------------------------------------ پنجره‌ها
    def open_info(self, med):
        open_info(self, med)

    def prefetch_info(self, med):
        if not knowledge.USE_WIKIPEDIA:
            return
        try:
            import wiki_ui
            wiki_ui.prefetch(self, med)
        except Exception:
            pass

    def open_notif(self):
        if self.store.settings['remind'] is None:
            self.store.settings['remind'] = 'on'
            self.store.save()
            self.request_notif_permission()
        NotifSettings(self).open()

    def after_notif(self):
        self.refresh_header()
        self.refresh_tray()

    def set_lang(self, code):
        if code == i18n.LANG:
            return
        self.store.settings['lang'] = code
        self.store.save()
        i18n.set_lang(code)
        self.ui_confirm = None
        self.build_ui()

    # ------------------------------------------------------------ زمان، چشمک و هشدار
    def on_start(self):
        Clock.schedule_interval(self._tick, 20)
        Clock.schedule_interval(self._anim, 1 / 12.)
        if self.store.settings['remind'] == 'on':
            self.request_notif_permission()
        Clock.schedule_once(lambda *_: self.check_alarms(), 2)

    def _anim(self, _dt):
        self.pulse = (1 - math.cos(2 * math.pi * time.time() / 2.2)) / 2
        for c in self.today_cells:
            c.redraw()

    def _tick(self, _dt):
        now = dt.datetime.now()
        day_changed = now.date() != self.today
        self.now, self.today = now, now.date()
        if day_changed:
            self.refresh_all()
        else:
            for c in self.cells.values():
                c.redraw()
            self.refresh_header()
            self.refresh_summary()
            self.refresh_tray()
        self.check_alarms()

    def check_alarms(self):
        st = self.store.settings
        if st['remind'] != 'on':
            return
        now = dt.datetime.now()
        nm = now.hour * 60 + now.minute
        for m, i, sl, key in L.due_list(self.store.meds, self.store.taken, now):
            if key in self.rung or nm - L.to_min(sl['time']) > 10:
                continue
            self.rung.add(key)
            if st['nSound']:
                self.play_tone(st['nTone'], vibrate=True)
            if st['nMsg']:
                self.system_notify(m, sl)

    def request_notif_permission(self):
        if platform == 'android':
            try:
                from android.permissions import request_permissions
                request_permissions(['android.permission.POST_NOTIFICATIONS'])
            except Exception:
                pass

    def system_notify(self, med, sl):
        # متن اعلان سیستمی را خود اندروید رسم می‌کند؛ پس بدون شکل‌دهی (sh)
        try:
            from plyer import notification
            body = '%s — %s %s' % (med['name'] or t('unnamed'), t(sl['dose'] + '_l'),
                                   i18n.fmt_time(sl['time']))
            notification.notify(title=t('note_title'), message=body,
                                app_name=t('app_title'), timeout=10)
        except Exception:
            pass

    def play_tone(self, tid, vibrate=False):
        try:
            from kivy.core.audio import SoundLoader
            path = tones.write_wav(tid, os.path.join(self.user_data_dir, 'tones'))
            snd = SoundLoader.load(path)
            if snd:
                if self._snd:
                    self._snd.stop()
                self._snd = snd
                snd.play()
        except Exception:
            pass
        if vibrate:
            try:
                from plyer import vibrator
                vibrator.pattern([0] + [v / 1000. for v in tones.TONES[tid]['vib']], -1)
            except Exception:
                pass

    # ------------------------------------------------------------ دکمهٔ بازگشت اندروید
    def _on_key(self, window, key, *args):
        if key == 27:
            if any(isinstance(w, ModalView) for w in Window.children):
                return False          # ModalView خودش بسته می‌شود
            if self.drawer_open:
                self.close_drawer()
                return True
        return False

    def on_pause(self):
        self.store.save()
        return True

    def on_stop(self):
        self.store.save()


if __name__ == '__main__':
    MedTrackerApp().run()
