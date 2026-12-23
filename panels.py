"""فهرست داروها، فرم تنظیم هر دارو، تنظیم اعلان و پنجرهٔ اطلاعات."""
import datetime as dt

from kivy.graphics import Color, Rectangle, RoundedRectangle, Line, PushMatrix, PopMatrix, Translate
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.stacklayout import StackLayout
from kivy.uix.widget import Widget

import i18n
import knowledge
import logic as L
import theme as T
from i18n import t, num
from rtl import rl, stack_orient, font
from widgets import (FaLabel, FaParagraph, Btn, primary_btn, IconBtn, Switch, DoseIcon,
                     FaInput, NumField, TimeField, paint, text_w)


def auto_h(box):
    box.bind(minimum_height=box.setter('height'))
    return box


def vbox(**kw):
    kw.setdefault('orientation', 'vertical')
    kw.setdefault('size_hint_y', None)
    kw.setdefault('spacing', dp(6))
    return auto_h(BoxLayout(**kw))


def hrow(widgets, height=dp(40), spacing=dp(6), **kw):
    """ردیف افقی راست‌به‌چپ: اولین ویجت سمت شروع."""
    r = BoxLayout(size_hint_y=None, height=height, spacing=spacing, **kw)
    for w in rl(widgets):
        r.add_widget(w)
    return r


def stack(widgets, spacing=dp(6)):
    s = StackLayout(orientation=stack_orient(), size_hint_y=None, spacing=spacing)
    auto_h(s)
    for w in widgets:
        s.add_widget(w)
    return s


def spacer():
    return Widget()


def chip(ftext, selected, cb, h=dp(36)):
    b = Btn(ftext, selected=selected, fit=True, size_hint=(None, None), height=h,
            font_size=sp(13), pad=dp(12))
    b.bind(on_release=lambda *_: cb())
    return b


def field(title, *content):
    box = vbox(spacing=dp(4))
    box.add_widget(FaLabel(ftext=title, size_hint_y=None, height=dp(22), font_size=sp(12.5),
                           color=T.MUTED, bold=True))
    for c in content:
        box.add_widget(c)
    return box


def hint(txt):
    return FaParagraph(ftext=txt, font_size=sp(12), color=T.MUTED)


class DoseBtn(ButtonBehavior, BoxLayout):
    def __init__(self, dose, selected, **kw):
        kw.setdefault('size_hint', (None, None))
        kw.setdefault('height', dp(36))
        kw.setdefault('padding', (dp(8), 0))
        kw.setdefault('spacing', dp(4))
        super().__init__(**kw)
        self.selected = selected
        label = t(dose)
        self.width = dp(20) + text_w(label, sp(12.5)) + dp(28)
        for w in rl([DoseIcon(dose, size=(dp(18), dp(18)), pos_hint={'center_y': .5}),
                     FaLabel(ftext=label, font_size=sp(12.5), halign='center')]):
            self.add_widget(w)
        with self.canvas.before:
            Color(*(T.ACCENT if selected else T.SURF2))
            self._r = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)])
            Color(*(T.ACCENT_EDGE if selected else T.LINE_STRONG))
            self._l = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(10)),
                           width=dp(1.4) if selected else 1)
        self.bind(pos=self._u, size=self._u)

    def _u(self, *_):
        self._r.pos, self._r.size = self.pos, self.size
        self._l.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(10))


class Spin(BoxLayout):
    """عدد با دو فلش کوچک بالا/پایین (کنار گزینهٔ هفته/ماهانه)"""

    def __init__(self, value, on_delta, **kw):
        kw.setdefault('size_hint', (None, None))
        kw.setdefault('size', (dp(70), dp(36)))
        super().__init__(**kw)
        arrows = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(26))
        up = IconBtn('up', size=(dp(26), dp(18)))
        dn = IconBtn('down', size=(dp(26), dp(18)))
        up.bind(on_release=lambda *_: on_delta(1))
        dn.bind(on_release=lambda *_: on_delta(-1))
        arrows.add_widget(up)
        arrows.add_widget(dn)
        paint(self, T.SURF2, radius=dp(8), border=T.LINE_STRONG)
        for w in rl([FaLabel(ftext=num(value), halign='center', bold=True), arrows]):
            self.add_widget(w)


def list_hint(m):
    n = L.list_days(m)
    if not n:
        return t('lh_manual_empty') if m['lmode'] == 'manual' else t('lh_always')
    last = i18n.fmt_full(L.list_last_day(m))
    if m['lmode'] == 'month':
        return t('lh_month', num(m['lnum']), num(n), last)
    if m['lmode'] == 'week':
        return t('lh_week', num(m['lnum']), last)
    return t('lh_manual', num(n), last)


def list_chip_text(m):
    if m['lmode'] == 'week':
        return t('n_week', num(m['lnum']))
    if m['lmode'] == 'month':
        return t('n_month', num(m['lnum']))
    return t('n_days', num(L.list_days(m)))


def kind_text(m):
    k = m['kind']
    if k == 'hourly':
        return t('sum_hourly', num(m['every']))
    if k == 'daily':
        return t('k_daily')
    if k == 'alt':
        return t('k_alt')
    return t('sum_weekly', i18n.day_name(m['weekday']))


# ---------------------------------------------------------------- کارت دارو
class MedCard(BoxLayout):
    def __init__(self, app, med, panel, **kw):
        kw.setdefault('orientation', 'vertical')
        kw.setdefault('size_hint_y', None)
        kw.setdefault('padding', dp(8))
        kw.setdefault('spacing', dp(6))
        super().__init__(**kw)
        auto_h(self)
        self.app, self.m, self.panel = app, med, panel
        old = not L.listed(med, dt.date.today())
        paint(self, T.LINE if old else T.SURF, radius=dp(12), border=T.LINE_STRONG)
        self.build()

    # -- کمکی
    def commit(self, table=True):
        self.app.store.save()
        if table:
            self.app.refresh_table()

    def open(self):
        return self.m['id'] in self.app.ui_open

    def build(self):
        self.clear_widgets()
        m, app = self.m, self.app
        editing = app.ui_editing == m['id']
        chev = IconBtn('chev_up' if self.open() else 'chev_down', size=(dp(34), dp(34)))
        chev.bind(on_release=lambda *_: self.toggle())
        if editing:
            self.name_in = FaInput(hint=t('name_hint'), height=dp(38))
            self.name_in.text = m['name']
            ok = IconBtn('tick', color=T.WHITE, box=T.GREEN)
            ok.bind(on_release=lambda *_: self.save_name())
            self.name_in.ti.bind(on_text_validate=lambda *_: self.save_name())
            head = hrow([chev, self.name_in, ok], height=dp(40))
        else:
            ed = IconBtn('pencil', box=T.SURF2)
            ed.bind(on_release=lambda *_: self.start_edit())
            de = IconBtn('trash', color=T.STOP, box=T.SURF2)
            de.bind(on_release=lambda *_: self.ask_del())
            head = hrow([chev, FaLabel(ftext=m['name'], bold=True, font_size=sp(15)), ed, de],
                        height=dp(40))
        self.add_widget(head)
        if app.ui_confirm == m['id']:
            self.add_widget(self._confirm())
        self.add_widget(self._cfg() if self.open() else self._sum())

    # -- رویدادهای سربرگ
    def toggle(self):
        ids = self.app.ui_open
        ids.discard(self.m['id']) if self.open() else ids.add(self.m['id'])
        self.build()

    def start_edit(self):
        self.app.ui_open.add(self.m['id'])
        self.app.ui_editing = self.m['id']
        self.build()
        self.name_in.ti.focus = True

    def save_name(self):
        v = self.name_in.text.strip()
        if v:
            if v != self.m['name']:
                self.m.pop('wiki', None)       # نام عوض شد؛ مقالهٔ قبلی دیگر معتبر نیست
            self.m['name'] = v
        self.app.ui_editing = None
        self.commit()
        self.build()
        self.app.prefetch_info(self.m)

    def ask_del(self):
        self.app.ui_confirm = self.m['id']
        self.build()

    def _confirm(self):
        yes = Btn(t('del_yes'), bg=T.STOP, fg=T.WHITE, fit=True, size_hint=(None, None),
                  height=dp(34), font_size=sp(12.5))
        no = Btn(t('cancel'), fit=True, size_hint=(None, None), height=dp(34), font_size=sp(12.5))
        yes.bind(on_release=lambda *_: self.panel.delete(self.m['id']))
        no.bind(on_release=lambda *_: self._cancel_del())
        box = vbox()
        box.add_widget(FaParagraph(ftext=t('del_q', self.m['name'] or t('unnamed')), color=T.STOP))
        box.add_widget(stack([yes, no]))
        return box

    def _cancel_del(self):
        self.app.ui_confirm = None
        self.build()

    # -- خلاصهٔ بسته
    def _sum(self):
        m = self.m
        items = [FaLabel(ftext=kind_text(m), bold=True, size_hint=(None, None), height=dp(30),
                         width=text_w(kind_text(m), sp(14), True) + dp(8), font_size=sp(14))]
        for sl in L.slots_for(m):
            txt = t(sl['dose']) + ((' ' + i18n.fmt_time(sl['time'])) if sl['time'] else '')
            c = BoxLayout(size_hint=(None, None), height=dp(30), spacing=dp(4), padding=(dp(6), 0))
            c.width = dp(18) + text_w(txt, sp(12)) + dp(22)
            paint(c, T.SURF2, radius=dp(8), border=T.LINE)
            for w in rl([DoseIcon(sl['dose'], size=(dp(16), dp(16)), pos_hint={'center_y': .5}),
                         FaLabel(ftext=txt, font_size=sp(12), halign='center')]):
                c.add_widget(w)
            items.append(c)
        if L.list_days(m):
            txt = t('sum_list', list_chip_text(m))
            c = FaLabel(ftext=txt, font_size=sp(12), halign='center', size_hint=(None, None),
                        height=dp(30), width=text_w(txt, sp(12)) + dp(18))
            paint(c, T.SURF2, radius=dp(8), border=T.LINE)
            items.append(c)
        if not L.listed(m, dt.date.today()):
            rn = Btn(t('renew'), fit=True, size_hint=(None, None), height=dp(30), font_size=sp(12))
            rn.bind(on_release=lambda *_: self._renew())
            items.append(rn)
        return stack(items, spacing=dp(5))

    def _renew(self):
        L.renew(self.m)
        self.commit()
        self.panel.rebuild()

    # -- فرم کامل
    def _cfg(self):
        m, app = self.m, self.app
        box = vbox(spacing=dp(10))
        # نوع برنامه
        kinds = [('hourly', 'k_hourly'), ('daily', 'k_daily'), ('alt', 'k_alt'), ('weekly', 'k_weekly')]
        box.add_widget(field(t('f_kind'), stack(
            [chip(t(lbl), m['kind'] == k, lambda k=k: self.set_kind(k)) for k, lbl in kinds])))
        if m['kind'] == 'hourly':
            box.add_widget(field(t('f_every'), stack(
                [chip(t('every_h', num(v)), m['every'] == v, lambda v=v: self.set_every(v))
                 for v in L.EVERY])))
            tf = TimeField(m.get('start', ''), self.on_start)
            box.add_widget(field(t('f_first'), hrow([tf, spacer()], height=dp(38)), hint(t('f_first_hint'))))
        else:
            minus = Btn('−', size_hint=(None, None), size=(dp(38), dp(36)), font_name='Roboto')
            plus = Btn('+', size_hint=(None, None), size=(dp(38), dp(36)), font_name='Roboto')
            minus.bind(on_release=lambda *_: self.change_count(-1))
            plus.bind(on_release=lambda *_: self.change_count(1))
            cnt = FaLabel(ftext=num(m['count']), halign='center', bold=True,
                          size_hint=(None, None), size=(dp(36), dp(36)))
            rows = [hrow([minus, cnt, plus, spacer()], height=dp(38), spacing=dp(4))]
            slots = L.slots_for(m)
            for i, sl in enumerate(slots):
                lab = FaLabel(ftext=(t('dose_n', num(i + 1)) if len(slots) > 1 else t('time')),
                              size_hint=(None, None), size=(dp(64), dp(36)), font_size=sp(13))
                tf = TimeField(sl['time'], lambda v, i=i: self.on_time(i, v))
                rows.append(hrow([lab, tf, spacer()], height=dp(38), spacing=dp(6)))
            box.add_widget(field(t('f_count'), *rows))
            if m['kind'] == 'weekly':
                box.add_widget(field(t('f_weekday'), stack(
                    [chip(i18n.day_name(i), m['weekday'] == i, lambda i=i: self.set_weekday(i))
                     for i in range(7)])))
        # مقدار هر نوبت
        intakes = []
        for i, sl in enumerate(L.slots_for(m)):
            top = t('dose_n', num(i + 1)) + (('  ·  ' + i18n.fmt_time(sl['time']))
                                              if m['kind'] == 'hourly' and sl['time'] else '')
            blk = vbox(spacing=dp(4), padding=dp(6))
            paint(blk, T.SURF2, radius=dp(10), border=T.LINE)
            blk.add_widget(FaLabel(ftext=top, bold=True, size_hint_y=None, height=dp(22),
                                   font_size=sp(13)))
            row = stack([FaLabel(ftext=t('amount'), size_hint=(None, None), height=dp(36),
                                 width=text_w(t('amount'), sp(13)) + dp(8), font_size=sp(13),
                                 color=T.MUTED)] +
                        [DoseBtnWrap(self, i, d, sl['dose'] == d) for d in L.DOSES])
            blk.add_widget(row)
            intakes.append(blk)
        box.add_widget(field(t('f_amount'), *intakes))
        box.add_widget(self._lbar())
        ok = primary_btn(t('save'), size_hint=(None, None), size=(dp(120), dp(42)), font_size=sp(15))
        ok.bind(on_release=lambda *_: self.done())
        box.add_widget(hrow([ok, spacer()], height=dp(44)))
        return box

    def _lbar(self):
        m = self.m
        items = []
        for mode, key in (('always', 'l_always'), ('week', 'l_week'), ('month', 'l_month'),
                          ('manual', 'l_manual')):
            items.append(chip(t(key), m['lmode'] == mode, lambda mode=mode: self.set_lmode(mode)))
            if m['lmode'] == mode and mode in ('week', 'month'):
                items.append(Spin(m['lnum'], self.on_lnum))
        if m['lmode'] == 'manual':
            nf = NumField(hint='10', width=dp(64), maxlen=3)
            nf.text = str(m['ldays'] or '')
            nf.bind(text=lambda _w, v: self.on_ldays(v))
            items.append(nf)
            items.append(FaLabel(ftext=t('days_unit'), size_hint=(None, None), height=dp(36),
                                 width=text_w(t('days_unit'), sp(13)) + dp(10), font_size=sp(13)))
        self.hint_lbl = hint(list_hint(m))
        return field(t('lbar'), stack(items), self.hint_lbl)

    # -- تغییرها
    def set_kind(self, k):
        L.set_kind(self.m, k, self.app.store.meds)
        self.commit()
        self.build()

    def set_every(self, v):
        self.m['every'] = v
        L.normalize(self.m)
        self.commit()
        self.build()

    def on_start(self, v):
        self.m['start'] = v
        L.normalize(self.m)
        self.commit()
        self.build()

    def change_count(self, d):
        if L.set_count(self.m, d):
            self.commit()
            self.build()

    def on_time(self, i, v):
        m = self.m
        m['times'][i] = v
        before = list(m['times'])
        L.sort_pairs(m)
        self.commit()
        if m['times'] != before:
            self.build()

    def set_weekday(self, i):
        self.m['weekday'] = i
        self.commit()
        self.build()

    def set_dose(self, i, d):
        self.m['doses'][i] = d
        self.commit()
        self.build()

    def set_lmode(self, mode):
        L.set_lmode(self.m, mode)
        self.commit()
        self.build()
        self.panel.rebuild_later()

    def on_lnum(self, d):
        L.set_lnum(self.m, d)
        self.commit()
        self.build()

    def on_ldays(self, v):
        L.set_ldays(self.m, v)
        self.commit()
        self.hint_lbl.ftext = list_hint(self.m)

    def done(self):
        self.app.ui_open.discard(self.m['id'])
        self.app.ui_editing = None
        self.commit()
        self.panel.rebuild()


class DoseBtnWrap(DoseBtn):
    def __init__(self, card, i, dose, selected, **kw):
        super().__init__(dose, selected, **kw)
        self.bind(on_release=lambda *_: card.set_dose(i, dose))


# ---------------------------------------------------------------- پنل فهرست
class ListPanel(BoxLayout):
    def __init__(self, app, **kw):
        kw.setdefault('orientation', 'vertical')
        kw.setdefault('padding', dp(10))
        kw.setdefault('spacing', dp(8))
        super().__init__(**kw)
        self.app = app
        paint(self, T.SURF, radius=dp(14), border=T.LINE_STRONG)
        close = IconBtn('close', box=T.SURF2)
        close.bind(on_release=lambda *_: app.close_drawer())
        self.close_btn = close
        self.add_widget(hrow([FaLabel(ftext=t('list_title'), bold=True, font_size=sp(18)), close],
                             height=dp(40)))
        self.name_in = FaInput(hint=t('name_hint'))
        self.name_in.ti.bind(on_text_validate=lambda *_: self.add_med())
        add = primary_btn(t('add'), size_hint=(None, None), size=(dp(104), dp(44)), font_size=sp(14))
        add.bind(on_release=lambda *_: self.add_med())
        self.add_widget(hrow([self.name_in, add], height=dp(46)))
        self.sv = ScrollView(do_scroll_x=False, bar_width=dp(3))
        self.col = vbox(spacing=dp(8))
        self.sv.add_widget(self.col)
        self.add_widget(self.sv)
        self._later = None
        self.rebuild()

    def show_close(self, on):
        self.close_btn.opacity = 1 if on else 0
        self.close_btn.disabled = not on

    def rebuild_later(self):
        pass

    def rebuild(self):
        app = self.app
        self.col.clear_widgets()
        if not app.store.meds:
            self.col.add_widget(FaParagraph(ftext=t('empty_list'), color=T.MUTED))
            return
        today = dt.date.today()
        cur = [m for m in app.store.meds if L.listed(m, today)]
        old = [m for m in app.store.meds if not L.listed(m, today)]
        for m in cur:
            self.col.add_widget(MedCard(app, m, self))
        if old:
            key = 'hide_old' if app.show_old else 'show_old'
            b = Btn(t(key, num(len(old))), size_hint_y=None, height=dp(38), font_size=sp(12.5))
            b.bind(on_release=lambda *_: self.toggle_old())
            self.col.add_widget(b)
            if app.show_old:
                for m in old:
                    self.col.add_widget(MedCard(app, m, self))

    def toggle_old(self):
        self.app.show_old = not self.app.show_old
        self.rebuild()

    def add_med(self):
        name = self.name_in.text.strip()
        if not name:
            self.name_in.ti.focus = True
            return
        med = L.new_med(name)
        self.app.store.add(med)
        self.app.ui_open.add(med['id'])
        self.name_in.text = ''
        self.app.after_add()
        self.app.prefetch_info(med)

    def delete(self, mid):
        self.app.ui_open.discard(mid)
        self.app.ui_confirm = None
        self.app.store.remove(mid)
        self.app.after_delete()


# ---------------------------------------------------------------- پنجرهٔ اطلاعات دارو
def open_info(app, med):
    mv = ModalView(size_hint=(.94, .86), background='', background_color=(0, 0, 0, 0),
                   overlay_color=T.SCRIM)
    box = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(8))
    paint(box, T.SURF, radius=dp(14))
    close = IconBtn('close', box=T.SURF2)
    close.bind(on_release=lambda *_: mv.dismiss())
    title = med['name'] if knowledge.SHOW_TITLE else ''
    box.add_widget(hrow([FaLabel(ftext=title, bold=True, font_size=sp(18)), close], height=dp(40)))
    body = BoxLayout(orientation='vertical', spacing=dp(6))
    box.add_widget(body)
    mv.add_widget(box)
    try:
        knowledge.fill_info(body, med, app)
    except Exception as e:   # خطای بانک اطلاعاتی نباید برنامه را ببندد
        body.add_widget(FaParagraph(ftext='Error: %s' % e, color=T.STOP))
    mv.open()
    return mv


# ---------------------------------------------------------------- تنظیم اعلان
class OptCard(ButtonBehavior, BoxLayout):
    def __init__(self, title, sub, selected, icon=None, **kw):
        kw.setdefault('orientation', 'vertical')
        kw.setdefault('padding', dp(8))
        kw.setdefault('spacing', dp(2))
        super().__init__(**kw)
        paint(self, T.ACCENT if selected else T.SURF2, radius=dp(12),
              border=T.ACCENT_EDGE if selected else T.LINE_STRONG, bw=dp(1.6) if selected else 1)
        if icon is not None:
            self.add_widget(icon)
        self.add_widget(FaLabel(ftext=title, bold=True, halign='center', size_hint_y=None,
                                height=dp(22)))
        self.add_widget(FaLabel(ftext=sub, halign='center', font_size=sp(11.5), color=T.MUTED,
                                size_hint_y=None, height=dp(18)))


class PhoneIcon(Widget):
    def __init__(self, kind, **kw):
        super().__init__(**kw)
        self.kind = kind
        self.bind(pos=self.draw, size=self.draw)

    def draw(self, *a):
        self.canvas.clear()
        h = min(self.height, dp(72))
        w = h * .55
        x, y = self.center_x - w / 2, self.center_y - h / 2
        with self.canvas:
            Color(*T.LINE_STRONG)
            Line(rounded_rectangle=(x, y, w, h, dp(6)), width=dp(1.4))
            Color(*T.TAKEN)
            if self.kind == 'small':
                RoundedRectangle(pos=(x + w * .15, y + h - h * .28), size=(w * .7, h * .16),
                                 radius=[dp(3)])
            else:
                RoundedRectangle(pos=(x + dp(2), y + h - h * .3), size=(w - dp(4), h * .18),
                                 radius=[dp(2)])


class NotifSettings(ModalView):
    def __init__(self, app, **kw):
        kw.setdefault('size_hint', (.94, .9))
        kw.setdefault('background', '')
        kw.setdefault('background_color', (0, 0, 0, 0))
        kw.setdefault('overlay_color', T.SCRIM)
        super().__init__(**kw)
        self.app = app
        self.box = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(8))
        paint(self.box, T.SURF, radius=dp(14))
        self.add_widget(self.box)
        self.bind(on_dismiss=lambda *_: app.after_notif())
        self.rebuild()

    def rebuild(self):
        st = self.app.store.settings
        on = st['remind'] == 'on'
        box = self.box
        box.clear_widgets()
        close = IconBtn('close', box=T.SURF2)
        close.bind(on_release=lambda *_: self.dismiss())
        box.add_widget(hrow([FaLabel(ftext=t('n_title'), bold=True, font_size=sp(18)), close],
                            height=dp(40)))
        sv = ScrollView(do_scroll_x=False, bar_width=dp(3))
        col = vbox(spacing=dp(12), padding=(0, dp(4)))
        sv.add_widget(col)
        box.add_widget(sv)
        # روشن/خاموش
        sw = Switch(active=on)
        sw.bind(active=lambda _w, v: self.power(v))
        txt = vbox(spacing=0)
        txt.add_widget(FaLabel(ftext=t('n_power'), bold=True, size_hint_y=None, height=dp(24)))
        txt.add_widget(FaLabel(ftext=t('n_is_on') if on else t('n_is_off'), size_hint_y=None,
                               height=dp(20), color=T.MUTED, font_size=sp(12)))
        col.add_widget(hrow([txt, sw], height=dp(48)))
        if on:
            col.add_widget(field(t('n_type'), hrow([
                self._opt(t('n_msg'), t('n_msg_s'), st['nMsg'], self.toggle_msg),
                self._opt(t('n_snd'), t('n_snd_s'), st['nSound'], self.toggle_snd)],
                height=dp(70), spacing=dp(8))))
            if st['nSound']:
                tones = []
                for tid in L.TONE_IDS:
                    play = IconBtn('play', color=T.INK, box=T.SURF2)
                    play.bind(on_release=lambda *_, tid=tid: self.app.play_tone(tid, vibrate=False))
                    pick = OptCard(t('tone_' + tid), t('tone_%s_d' % tid), st['nTone'] == tid)
                    pick.bind(on_release=lambda *_, tid=tid: self.set_tone(tid))
                    tones.append(hrow([play, pick], height=dp(62), spacing=dp(8)))
                col.add_widget(field(t('n_sound'), *tones, hint(t('n_sound_hint'))))
            if st['nMsg']:
                col.add_widget(field(t('n_size'), hrow([
                    self._opt(t('n_small'), t('n_small_s'), st['nSize'] == 'small',
                              lambda: self.set_size('small'), PhoneIcon('small')),
                    self._opt(t('n_wide'), t('n_wide_s'), st['nSize'] == 'wide',
                              lambda: self.set_size('wide'), PhoneIcon('wide'))],
                    height=dp(116), spacing=dp(8))))
        else:
            col.add_widget(hint(t('n_off_hint')))
        done = primary_btn(t('n_done'), size_hint=(None, None), size=(dp(120), dp(42)))
        done.bind(on_release=lambda *_: self.dismiss())
        box.add_widget(hrow([done, spacer()], height=dp(46)))

    def _opt(self, title, sub, sel, cb, icon=None):
        o = OptCard(title, sub, sel, icon=icon)
        o.bind(on_release=lambda *_: cb())
        return o

    def _save(self):
        self.app.store.save()
        self.rebuild()
        self.app.refresh_tray()

    def power(self, v):
        st = self.app.store.settings
        st['remind'] = 'on' if v else 'off'
        if v:
            self.app.request_notif_permission()
        self._save()

    def toggle_msg(self):
        st = self.app.store.settings
        if st['nMsg'] and not st['nSound']:
            return
        st['nMsg'] = not st['nMsg']
        self._save()

    def toggle_snd(self):
        st = self.app.store.settings
        if st['nSound'] and not st['nMsg']:
            return
        st['nSound'] = not st['nSound']
        self._save()

    def set_tone(self, tid):
        self.app.store.settings['nTone'] = tid
        self.app.play_tone(tid, vibrate=False)
        self._save()

    def set_size(self, s):
        self.app.store.settings['nSize'] = s
        self._save()


# ---------------------------------------------------------------- کارت یادآوری (کشیدن به راست = مصرف شد)
class NoteCard(BoxLayout):
    def __init__(self, app, med, slot, sl, key, wide, **kw):
        kw.setdefault('size_hint', (1, None) if wide else (None, None))
        kw.setdefault('height', dp(54))
        kw.setdefault('padding', dp(6))
        kw.setdefault('spacing', dp(6))
        super().__init__(**kw)
        if not wide:
            self.width = dp(172)
        self.app, self.key, self._dx = app, key, 0
        with self.canvas.before:
            PushMatrix()
            self._tr = Translate(0, 0)
        with self.canvas.after:
            PopMatrix()
        paint(self, T.ACCENT, radius=dp(10), border=T.ACCENT_EDGE)
        icon = DoseIcon(sl['dose'], size=(dp(22), dp(22)), pos_hint={'center_y': .5})
        name = med['name'] or t('unnamed')
        info = BoxLayout(orientation='vertical')
        info.add_widget(FaLabel(ftext=name, bold=True, font_size=sp(13)))
        info.add_widget(FaLabel(ftext='%s · %s' % (t(sl['dose'] + '_l'), i18n.fmt_time(sl['time'])),
                                font_size=sp(11), color=T.MUTED))
        ok = IconBtn('tick', color=T.WHITE, box=T.GREEN, size=(dp(36), dp(36)))
        ok.bind(on_release=lambda *_: app.take_key(key))
        for w in rl([icon, info, ok]):
            self.add_widget(w)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            for ch in self.children:
                if ch.collide_point(*touch.pos) and isinstance(ch, IconBtn):
                    return ch.on_touch_down(touch)
            touch.grab(self)
            self._x0 = touch.x
            return True
        return False

    def on_touch_move(self, touch):
        if touch.grab_current is self:
            self._dx = max(0, touch.x - self._x0)
            self._tr.x = self._dx
            self.opacity = max(.3, 1 - self._dx / (self.width * 1.2))
            return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if touch.grab_current is self:
            touch.ungrab(self)
            if self._dx > self.width * .35:
                self.app.take_key(self.key)
            else:
                self._tr.x = 0
                self.opacity = 1
            self._dx = 0
            return True
        return super().on_touch_up(touch)
