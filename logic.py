"""منطق برنامه (بدون وابستگی به Kivy؛ قابل تست)."""
import json
import os
import uuid
import datetime as dt

from jalali import weekday_index

DOSES = ('half', 'three', 'whole')
DOSE_SHORT = {'half': '½', 'three': '¾', 'whole': '۱'}
DOSE_LONG = {'half': 'نیم قرص', 'three': 'سه‌چهارم قرص', 'whole': 'یک قرص کامل'}
KINDS = (('every', 'هر چند ساعت'), ('daily', 'روزانه'),
         ('alt', 'یک روز درمیان'), ('weekly', 'هفتگی'))
EVERY = (3, 6, 8, 12)

_P2L = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')


def d2s(d):
    return d.isoformat()


def s2d(s):
    return dt.date.fromisoformat(s)


def new_id():
    return uuid.uuid4().hex[:10]


def norm_time(s):
    s = (s or '').translate(_P2L).strip().replace('٫', ':').replace('.', ':')
    if not s:
        return ''
    parts = s.split(':')
    try:
        h = int(parts[0])
        m = int(parts[1]) if len(parts) > 1 and parts[1] else 0
    except ValueError:
        return ''
    if not (0 <= h < 24 and 0 <= m < 60):
        return ''
    return '%02d:%02d' % (h, m)


def to_min(t):
    t = norm_time(t)
    if not t:
        return None
    return int(t[:2]) * 60 + int(t[3:])


def new_med(**kw):
    m = {'id': new_id(), 'name': '', 'kind': 'every', 'every': 8, 'dose': 'whole',
         'time': '', 'start': d2s(dt.date.today()), 'days': 0, 'stopped': '',
         'weekday': 0, 'anchor': ''}
    m.update(kw)
    return normalize(m)


def normalize(m):
    m = dict(m)
    m['name'] = str(m.get('name', '')).strip()
    if m.get('kind') not in [k for k, _ in KINDS]:
        m['kind'] = 'daily'
    if m.get('every') not in EVERY:
        m['every'] = 8
    if m.get('dose') not in DOSES:
        m['dose'] = 'whole'
    m['time'] = norm_time(m.get('time', ''))
    try:
        m['days'] = max(0, int(m.get('days') or 0))
    except (TypeError, ValueError):
        m['days'] = 0
    try:
        m['weekday'] = int(m.get('weekday') or 0) % 7
    except (TypeError, ValueError):
        m['weekday'] = 0
    m.setdefault('id', new_id())
    m.setdefault('start', d2s(dt.date.today()))
    m['stopped'] = m.get('stopped') or ''
    m['anchor'] = m.get('anchor') or ''
    return m


def slots_for(m):
    """برای هر نوبت در روز، دقیقهٔ شروع یا None (اگر ساعت نامشخص)."""
    t0 = to_min(m.get('time'))
    if m['kind'] == 'every':
        h = m['every']
        n = 24 // h
        if t0 is None:
            return [None] * n
        return [(t0 + k * h * 60) % 1440 for k in range(n)]
    return [t0]


def anchor_of(m, meds=None):
    if m.get('anchor'):
        return s2d(m['anchor'])
    st = s2d(m['start'])
    if not meds:
        return st
    autos = [x for x in meds if x['kind'] == 'alt' and not x.get('anchor')]
    for i, x in enumerate(autos):
        if x['id'] == m['id']:
            return st + dt.timedelta(days=i % 2)   # داروهای درمیان خودکار یک روز در میان جابه‌جا می‌شوند
    return st


def course(m, d):
    """'before' | 'active' | 'ended'"""
    st = s2d(m['start'])
    if d < st:
        return 'before'
    if m.get('stopped') and d >= s2d(m['stopped']):
        return 'ended'
    n = int(m.get('days') or 0)
    if n > 0 and d > st + dt.timedelta(days=n - 1):
        return 'ended'
    return 'active'


def scheduled(m, d, meds=None):
    if course(m, d) != 'active':
        return False
    k = m['kind']
    if k == 'weekly':
        return weekday_index(d) == m['weekday']
    if k == 'alt':
        return (d - anchor_of(m, meds)).days % 2 == 0
    return True


def sort_pairs(pairs):
    """pairs: [(minute|None, obj)] -> مرتب بر اساس ساعت؛ بدون ساعت آخر."""
    return sorted(pairs, key=lambda p: (p[0] is None, p[0] or 0))


def fmt_hm(mn):
    return '%02d:%02d' % (mn // 60, mn % 60)


def summary(m):
    """مشخصات دارو در یک خط."""
    k = m['kind']
    if k == 'every':
        p = ['هر %d ساعت' % m['every']]
    elif k == 'daily':
        p = ['روزانه']
    elif k == 'alt':
        p = ['یک‌روزدرمیان']
    else:
        from jalali import WEEKDAYS
        p = ['هفتگی ' + WEEKDAYS[m['weekday']]]
    p.append(DOSE_SHORT[m['dose']])
    if m.get('time'):
        p.append(m['time'])
    if m.get('days'):
        p.append('%d روز' % m['days'])
    if m.get('stopped'):
        p.append('متوقف')
    return ' · '.join(p)


def due_list(meds, taken, now):
    """نوبت‌هایی که وقتشان رسیده (تا ۲ ساعت پیش) و هنوز مصرف نشده‌اند."""
    out = []
    today = now.date()
    nm = now.hour * 60 + now.minute
    iso = d2s(today)
    for m in meds:
        if not scheduled(m, today, meds):
            continue
        done = taken.get(iso, {}).get(m['id'], [])
        for i, t in enumerate(slots_for(m)):
            if t is None or i in done:
                continue
            if t <= nm < t + 120:
                out.append((m, i, t))
    return out


class Store:
    def __init__(self, path):
        self.path = path
        self.meds = []
        self.taken = {}
        self.settings = {'off': 'hatch'}

    def load(self):
        try:
            with open(self.path, encoding='utf-8') as f:
                d = json.load(f)
            self.meds = [normalize(m) for m in d.get('meds', [])]
            self.taken = d.get('taken', {})
            self.settings.update(d.get('settings', {}))
        except (OSError, ValueError):
            pass

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path) or '.', exist_ok=True)
            tmp = self.path + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump({'meds': self.meds, 'taken': self.taken,
                           'settings': self.settings}, f, ensure_ascii=False)
            os.replace(tmp, self.path)
        except OSError:
            pass

    def get(self, mid):
        for m in self.meds:
            if m['id'] == mid:
                return m

    def put(self, med):
        for i, m in enumerate(self.meds):
            if m['id'] == med['id']:
                self.meds[i] = med
                break
        else:
            self.meds.append(med)
        self.save()

    def remove(self, mid):
        self.meds = [m for m in self.meds if m['id'] != mid]
        for day in self.taken.values():
            day.pop(mid, None)
        self.save()

    def is_taken(self, iso, mid, slot):
        return slot in self.taken.get(iso, {}).get(mid, [])

    def toggle(self, iso, mid, slot):
        lst = self.taken.setdefault(iso, {}).setdefault(mid, [])
        if slot in lst:
            lst.remove(slot)
        else:
            lst.append(slot)
        self.save()
