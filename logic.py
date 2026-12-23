"""منطق برنامه (بدون وابستگی به Kivy؛ قابل تست). همان مدل نسخهٔ وب."""
import datetime as dt
import json
import os
import uuid

from jalali import weekday_index

KINDS = ('hourly', 'daily', 'alt', 'weekly')
EVERY = (3, 6, 8, 12)
DOSES = ('full', 'half', 'three')
DOSE_F = {'full': 1.0, 'half': 0.5, 'three': 0.75}
LMODES = ('always', 'week', 'month', 'manual')
TONE_IDS = ('short', 'double', 'bell', 'alarm', 'long')

_P2L = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')


def d2s(d):
    return d.isoformat()


def s2d(s):
    return dt.date.fromisoformat(s)


def new_id():
    return 'm' + uuid.uuid4().hex[:9]


def norm_time(s):
    """«8:5» / «۰۸:۰۵» / «0805» -> «08:05»؛ نامعتبر -> ''"""
    s = (s or '').translate(_P2L).strip().replace('٫', ':').replace('.', ':')
    if not s:
        return ''
    if ':' not in s and s.isdigit() and len(s) in (3, 4):
        s = s[:-2] + ':' + s[-2:]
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
    return int(t[:2]) * 60 + int(t[3:]) if t else None


def epoch_day(d):
    return d.toordinal()


def parity(d):
    return epoch_day(d) % 2


def new_med(name, today=None):
    today = today or dt.date.today()
    return normalize({
        'id': new_id(), 'name': name.strip(), 'kind': 'daily', 'every': 8,
        'start': '08:00', 'count': 1, 'times': ['08:00'], 'doses': ['full'],
        'weekday': 0, 'anchor': d2s(today), 'lmode': 'always', 'lnum': 1,
        'ldays': 0, 'lfrom': d2s(today)}, today)


def n_hourly(m):
    return 24 // m['every']


def slots_for(m):
    """[{'time': 'HH:MM' یا '', 'dose': ...}]"""
    if m['kind'] == 'hourly':
        n = n_hourly(m)
        if m.get('start'):
            s0 = to_min(m['start'])
            mins = sorted((s0 + k * m['every'] * 60) % 1440 for k in range(n))
            times = ['%02d:%02d' % (x // 60, x % 60) for x in mins]
        else:
            times = [''] * n
    else:
        times = list(m['times'][:m['count']])
    doses = m['doses']
    return [{'time': tm, 'dose': doses[i] if i < len(doses) else 'full'}
            for i, tm in enumerate(times)]


def list_days(m):
    mode = m['lmode']
    if mode == 'manual':
        return m.get('ldays') or 0
    if mode == 'week':
        return 7 * (m.get('lnum') or 1)
    if mode == 'month':
        return 30 * (m.get('lnum') or 1)
    return 0


def listed(m, d):
    n = list_days(m)
    if not n or not m.get('lfrom'):
        return True
    k = (d - s2d(m['lfrom'])).days
    return 0 <= k < n


def list_last_day(m):
    n = list_days(m)
    return s2d(m['lfrom']) + dt.timedelta(days=n - 1) if n else None


def manual_ended(m, d):
    """روزهای بعد از پایان فهرست «دستی» (خانهٔ قرمز «توقف مصرف»)"""
    n = list_days(m)
    return m['lmode'] == 'manual' and bool(n) and (d - s2d(m['lfrom'])).days >= n


def scheduled(m, d):
    if not listed(m, d):
        return False
    if m['kind'] == 'alt':
        return (d - s2d(m['anchor'])).days % 2 == 0
    if m['kind'] == 'weekly':
        return weekday_index(d) == m['weekday']
    return True


def auto_anchor(meds, except_id=None, today=None):
    """روز شروع «یک روز در میان» طوری که داروهای درمیان هم‌روز نشوند."""
    today = today or dt.date.today()
    c = [0, 0]
    for x in meds:
        if x['id'] != except_id and x['kind'] == 'alt' and x.get('anchor'):
            c[parity(s2d(x['anchor']))] += 1
    tp = parity(today)
    want = tp if c[tp] <= c[1 - tp] else 1 - tp
    return d2s(today if want == tp else today + dt.timedelta(days=1))


def normalize(m, today=None):
    today = today or dt.date.today()
    m['name'] = str(m.get('name', '')).strip()
    if m.get('kind') not in KINDS:
        m['kind'] = 'daily'
    if m.get('every') not in EVERY:
        m['every'] = 8
    if m.get('lmode') not in LMODES:
        m['lmode'] = 'always'
    m['lnum'] = m['lnum'] if isinstance(m.get('lnum'), int) and m['lnum'] > 0 else 1
    m['ldays'] = m['ldays'] if isinstance(m.get('ldays'), int) and m['ldays'] > 0 else 0
    m['lfrom'] = m.get('lfrom') or d2s(today)
    m['anchor'] = m.get('anchor') or d2s(today)
    m['start'] = norm_time(m.get('start', '')) if m.get('start') else ''
    try:
        m['weekday'] = int(m.get('weekday') or 0) % 7
    except (TypeError, ValueError):
        m['weekday'] = 0
    try:
        m['count'] = max(1, min(6, int(m.get('count') or 1)))
    except (TypeError, ValueError):
        m['count'] = 1
    m['times'] = [norm_time(x) for x in (m.get('times') or [])]
    m['doses'] = [x if x in DOSES else 'full' for x in (m.get('doses') or [])]
    if m['kind'] != 'hourly':
        while len(m['times']) < m['count']:
            m['times'].append('')
    n = len(slots_for(m))
    while len(m['doses']) < n:
        m['doses'].append('full')
    m.setdefault('id', new_id())
    return m


def sort_pairs(m):
    """نوبت‌ها را بر اساس ساعت مرتب می‌کند (فقط اگر همهٔ ساعت‌ها پر باشند)."""
    ts = m['times'][:m['count']]
    if any(not x for x in ts):
        return
    pairs = sorted(zip(ts, m['doses'][:m['count']]), key=lambda p: p[0])
    m['times'] = [p[0] for p in pairs] + m['times'][m['count']:]
    m['doses'] = [p[1] for p in pairs] + m['doses'][m['count']:]


def set_kind(m, kind, meds, today=None):
    m['kind'] = kind
    if kind == 'alt':
        m['anchor'] = auto_anchor(meds, m['id'], today)
    return normalize(m, today)


def set_count(m, delta):
    c = max(1, min(6, m['count'] + delta))
    if c != m['count']:
        m['count'] = c
        normalize(m)
        sort_pairs(m)
        return True
    return False


def set_lmode(m, mode, today=None):
    m['lmode'] = mode
    m['lfrom'] = d2s(today or dt.date.today())


def set_lnum(m, delta):
    mx = 52 if m['lmode'] == 'week' else 12
    m['lnum'] = max(1, min(mx, (m.get('lnum') or 1) + delta))


def set_ldays(m, v, today=None):
    try:
        v = int(str(v).translate(_P2L))
    except ValueError:
        v = 0
    m['ldays'] = min(v, 365) if v > 0 else 0
    m['lfrom'] = d2s(today or dt.date.today())


def renew(m, today=None):
    m['lfrom'] = d2s(today or dt.date.today())


def key_of(mid, iso, slot):
    return '%s|%s|%d' % (mid, iso, slot)


def due_list(meds, taken, now):
    """نوبت‌های امروز که ساعتشان رسیده و ثبت نشده‌اند: [(med, slot, 'HH:MM', key)]"""
    nm = now.hour * 60 + now.minute
    today = now.date()
    iso = d2s(today)
    out = []
    for m in meds:
        if not scheduled(m, today):
            continue
        for i, s in enumerate(slots_for(m)):
            if not s['time'] or to_min(s['time']) > nm:
                continue
            k = key_of(m['id'], iso, i)
            if taken.get(k):
                continue
            out.append((m, i, s, k))
    out.sort(key=lambda x: to_min(x[2]['time']))
    return out


def day_summary(meds, taken, now):
    """-> (امروز: کل, انجام‌شده, گذشته‌ی ثبت‌نشده, نوبت بعدی یا None)"""
    nm = now.hour * 60 + now.minute
    today = now.date()
    iso = d2s(today)
    total = done = late = 0
    nxt = None
    for m in meds:
        if not scheduled(m, today):
            continue
        for i, s in enumerate(slots_for(m)):
            total += 1
            if taken.get(key_of(m['id'], iso, i)):
                done += 1
                continue
            if not s['time']:
                continue
            mm = to_min(s['time'])
            if mm < nm:
                late += 1
            elif nxt is None or mm < nxt['mm']:
                nxt = {'mm': mm, 'name': m['name'], 'time': s['time'], 'dose': s['dose']}
    return total, done, late, nxt


class Store:
    DEFAULTS = {'lang': 'fa', 'off': 'hatch', 'remind': None, 'nMsg': True,
                'nSound': False, 'nTone': 'short', 'nSize': 'small'}

    def __init__(self, path):
        self.path = path
        self.meds = []
        self.taken = {}
        self.settings = dict(self.DEFAULTS)

    def load(self):
        try:
            with open(self.path, encoding='utf-8') as f:
                d = json.load(f)
        except (OSError, ValueError):
            return
        self.meds = [normalize(m) for m in d.get('meds', []) if m.get('name')]
        self.taken = {k: v for k, v in d.get('taken', {}).items() if v}
        self.settings.update(d.get('settings', {}))
        s = self.settings
        if s['lang'] not in ('fa', 'en'):
            s['lang'] = 'fa'
        if s['off'] not in ('hatch', 'solid'):
            s['off'] = 'hatch'
        if s['nTone'] not in TONE_IDS:
            s['nTone'] = 'short'
        if s['nSize'] not in ('small', 'wide'):
            s['nSize'] = 'small'
        if not s['nMsg'] and not s['nSound']:
            s['nMsg'] = True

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

    def add(self, med):
        self.meds.append(med)
        self.save()

    def remove(self, mid):
        self.meds = [m for m in self.meds if m['id'] != mid]
        for k in [k for k in self.taken if k.split('|')[0] == mid]:
            del self.taken[k]
        self.save()

    def is_taken(self, mid, iso, slot):
        return bool(self.taken.get(key_of(mid, iso, slot)))

    def toggle(self, mid, iso, slot):
        k = key_of(mid, iso, slot)
        if self.taken.get(k):
            del self.taken[k]
        else:
            self.taken[k] = 1
        self.save()

    def take_key(self, key):
        self.taken[key] = 1
        self.save()
