"""نمایش اطلاعات ویکی‌پدیا داخل پنجرهٔ اطلاعات دارو (Kivy)."""
import json
import os

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.scrollview import ScrollView
from kivy.network.urlrequest import UrlRequest

import i18n
import knowledge
import theme as T
import wiki
from i18n import t
from panels import vbox, stack
from widgets import FaLabel, FaParagraph, Btn, paint


def kivy_fetch(url, ok, err):
    """درخواست ناهمزمان با UrlRequest (HTTPS؛ در اندروید با certifi)."""
    kw = {}
    try:
        import certifi
        kw['ca_file'] = certifi.where()
    except Exception:
        pass

    def good(_r, res):
        if isinstance(res, (bytes, str)):
            try:
                res = json.loads(res)
            except ValueError:
                err('bad response')
                return
        ok(res)
    UrlRequest(url, on_success=good, on_failure=lambda _r, _res: err('http'),
               on_error=lambda _r, e: err(str(e)), on_redirect=good,
               req_headers={'User-Agent': wiki.UA, 'Accept': 'application/json'},
               timeout=20, **kw)


def _cache(app):
    c = getattr(app, '_wiki_cache', None)
    if not isinstance(c, wiki.Cache):
        c = app._wiki_cache = wiki.Cache(os.path.join(app.user_data_dir, 'wiki_cache.json'))
    return c


def prefetch(app, med):
    """بعد از ثبت دارو، مقاله را بی‌صدا ذخیره می‌کند تا بعداً بدون اینترنت هم باز شود."""
    try:
        wiki.lookup(med['name'], i18n.LANG, kivy_fetch, _cache(app), lambda r: None, lambda m: None,
                    title=(med.get('wiki') or {}).get(wiki.host(i18n.LANG)))
    except Exception:
        pass


def variant_items(med):
    """بخش «انواع و دوزها» از فهرست دستی knowledge.VARIANTS (اگر با نام دارو بخورد)."""
    items = []
    L = 0 if i18n.LANG == 'fa' else 1
    for v in knowledge.find_variants(med['name']):
        items.append(('h3', v['title'][L]))
        items.append(('p', v['note'][L]))
        for (n, d) in v['rows']:
            items.append(('card', (n[L], d[L])))
        items.append(('small', v['source'][L]))
    return items


def article_items(r, med):
    """مقاله را به گروه‌های «درباره، فواید، عوارض، هشدارها، بیشتر» و در آخر «انواع و دوزها» می‌چیند."""
    groups = dict(wiki.categorize(wiki.sections(r['text'], r['lang']), r['lang']))
    items = []

    def add(secs):
        for level, h, paras in secs:
            if h:
                items.append(('h%d' % min(level, 3), h))
            items.extend(('p', p) for p in paras)
    for g in ('about', 'uses', 'effects', 'warnings', 'other'):
        if g in groups:
            items.append(('group', t('g_' + g)))
            add(groups[g])
    return items, groups.get('types', [])


def fill(container, med, app):
    container.clear_widgets()
    state = {'n': 0}

    def run(title=None):
        state['n'] += 1
        mine = state['n']
        container.clear_widgets()
        container.add_widget(FaLabel(ftext=t('wiki_loading'), halign='center', color=T.MUTED))

        def result(r):
            if mine == state['n']:
                show(r)

        def error(msg):
            if mine == state['n']:
                show(None, error=True)
        try:
            wiki.lookup(med['name'], i18n.LANG, kivy_fetch, _cache(app), result, error,
                        title=title or (med.get('wiki') or {}).get(wiki.host(i18n.LANG)))
        except Exception:
            show(None, error=True)

    def show(r, error=False):
        container.clear_widgets()
        head = vbox(spacing=dp(4))
        items = []
        types_secs = []
        if r:
            head.add_widget(FaLabel(ftext=r['title'], bold=True, font_size=sp(17), size_hint_y=None,
                                    height=dp(30)))
            if r.get('cached'):
                head.add_widget(FaLabel(ftext=t('wiki_cached'), font_size=sp(11), color=T.MUTED,
                                        size_hint_y=None, height=dp(18)))
            if r.get('alts'):
                head.add_widget(FaLabel(ftext=t('wiki_other'), font_size=sp(12), color=T.MUTED,
                                        size_hint_y=None, height=dp(20)))
                chips = []
                for a in r['alts'][:4]:
                    b = Btn(a, fit=True, size_hint=(None, None), height=dp(32), font_size=sp(12),
                            pad=dp(10))
                    b.bind(on_release=lambda *_, a=a: pick(a))
                    chips.append(b)
                head.add_widget(stack(chips, spacing=dp(5)))
            items, types_secs = article_items(r, med)
        else:
            head.add_widget(FaParagraph(ftext=t('wiki_err') if error else t('wiki_none'),
                                        color=T.STOP if error else T.MUTED))
            if error:
                retry = Btn(t('wiki_retry'), fit=True, size_hint=(None, None), height=dp(38))
                retry.bind(on_release=lambda *_: run())
                head.add_widget(retry)
        container.add_widget(head)
        # در آخر: انواع و دوزها (ویکی‌پدیا + فهرست دستی)
        var = variant_items(med)
        items.append(('group', t('g_types')))
        for level, h, paras in types_secs:
            if h:
                items.append(('h%d' % min(level, 3), h))
            items.extend(('p', p) for p in paras)
        items.extend(var)
        if not types_secs and not var:
            items.append(('p', t('types_none')))
        if r:
            items.append(('small', t('wiki_src', r['lang'].upper(), r['url'])))
        items.append(('small', t('wiki_disc')))
        sv = ScrollView(do_scroll_x=False, bar_width=dp(3))
        col = vbox(spacing=dp(6), padding=(0, dp(6)))
        sv.add_widget(col)
        container.add_widget(sv)
        feed(col, items, 0)

    def feed(col, items, i):
        """چند مورد در هر فریم اضافه می‌شود تا متن بلند رابط را قفل نکند."""
        if i > 0 and col.parent is None:
            return
        for kind, val in items[i:i + 4]:
            col.add_widget(make_item(kind, val))
        if i + 4 < len(items):
            Clock.schedule_once(lambda *_: feed(col, items, i + 4), 0)

    def pick(title):
        med.setdefault('wiki', {})[wiki.host(i18n.LANG)] = title
        app.store.save()
        run(title)

    run()


def make_item(kind, val):
    if kind == 'group':
        lb = FaLabel(ftext=val, bold=True, font_size=sp(16), size_hint_y=None, height=dp(36),
                     padding=(dp(10), 0))
        paint(lb, T.ACCENT, radius=dp(8))
        return lb
    if kind in ('h1', 'h2', 'h3', 'h0'):
        return FaLabel(ftext=val, bold=True, size_hint_y=None, color=T.INK,
                       font_size=sp(15 if kind in ('h1', 'h2') else 14), height=dp(30))
    if kind == 'card':
        name, detail = val
        box = vbox(spacing=dp(2), padding=dp(8))
        paint(box, T.SURF2, radius=dp(10), border=T.LINE)
        box.add_widget(FaLabel(ftext=name, bold=True, size_hint_y=None, height=dp(24), font_size=sp(14)))
        box.add_widget(FaParagraph(ftext=detail, font_size=sp(13)))
        return box
    if kind == 'small':
        return FaParagraph(ftext=val, font_size=sp(11), color=T.MUTED)
    return FaParagraph(ftext=val, font_size=sp(13.5))
