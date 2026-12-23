import datetime as dt
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import i18n  # noqa: E402
import logic as L  # noqa: E402
import tones  # noqa: E402
from jalali import to_jalali, weekday_index, week_start  # noqa: E402

D = dt.date(2026, 12, 12)   # شنبه ۲۱ آذر ۱۴۰۵


class TestDates(unittest.TestCase):
    def test_jalali(self):
        self.assertEqual(to_jalali(D), (1405, 9, 21))
        self.assertEqual(weekday_index(D), 0)                 # شنبه
        self.assertEqual(week_start(dt.date(2026, 12, 16)), D)

    def test_format(self):
        i18n.set_lang('fa')
        self.assertEqual(i18n.fmt_time('14:05'), '۰۲:۰۵ ب.ظ')
        self.assertEqual(i18n.fmt_time('00:30'), '۱۲:۳۰ ق.ظ')
        i18n.set_lang('en')
        self.assertEqual(i18n.fmt_time('14:05'), '02:05 PM')
        self.assertEqual(i18n.fmt_dm(D), 'December 12')
        i18n.set_lang('fa')
        self.assertEqual(i18n.fmt_dm(D), '۲۱ آذر')


class TestSlots(unittest.TestCase):
    def test_hourly(self):
        m = L.new_med('a', D)
        L.set_kind(m, 'hourly', [m], D)
        m['every'], m['start'] = 8, '06:00'
        L.normalize(m, D)
        self.assertEqual([s['time'] for s in L.slots_for(m)], ['06:00', '14:00', '22:00'])
        m['start'] = ''
        self.assertEqual([s['time'] for s in L.slots_for(m)], ['', '', ''])
        m['every'] = 12
        self.assertEqual(len(L.slots_for(m)), 2)

    def test_daily_count_and_sort(self):
        m = L.new_med('a', D)
        L.set_count(m, 1)
        L.set_count(m, 1)
        self.assertEqual(m['count'], 3)
        m['times'][:3] = ['20:00', '08:00', '14:00']
        m['doses'][:3] = ['half', 'full', 'three']
        L.sort_pairs(m)
        self.assertEqual(m['times'][:3], ['08:00', '14:00', '20:00'])
        self.assertEqual(m['doses'][:3], ['full', 'three', 'half'])
        L.set_count(m, -10)
        self.assertEqual(m['count'], 1)

    def test_norm_time(self):
        self.assertEqual(L.norm_time('۸:۵'), '08:05')
        self.assertEqual(L.norm_time('0930'), '09:30')
        self.assertEqual(L.norm_time('25:00'), '')
        self.assertEqual(L.norm_time(''), '')


class TestSchedule(unittest.TestCase):
    def test_alt_and_weekly(self):
        a = L.new_med('a', D)
        L.set_kind(a, 'alt', [a], D)
        b = L.new_med('b', D)
        L.set_kind(b, 'alt', [a, b], D)
        days = [D + dt.timedelta(days=i) for i in range(6)]
        for d in days:   # دو داروی درمیان هم‌روز نمی‌شوند
            self.assertNotEqual(L.scheduled(a, d), L.scheduled(b, d))
        w = L.new_med('w', D)
        w['kind'], w['weekday'] = 'weekly', 2        # دوشنبه
        on = [d for d in days + [D + dt.timedelta(days=9)] if L.scheduled(w, d)]
        self.assertEqual([weekday_index(d) for d in on], [2, 2])


class TestListDuration(unittest.TestCase):
    def test_always(self):
        m = L.new_med('a', D)
        self.assertTrue(L.listed(m, D + dt.timedelta(days=400)))

    def test_week_and_month(self):
        m = L.new_med('a', D)
        L.set_lmode(m, 'week', D)
        self.assertTrue(L.listed(m, D + dt.timedelta(days=6)))
        self.assertFalse(L.listed(m, D + dt.timedelta(days=7)))
        L.set_lnum(m, 1)                       # ۲ هفته
        self.assertTrue(L.listed(m, D + dt.timedelta(days=13)))
        self.assertFalse(L.listed(m, D + dt.timedelta(days=14)))
        L.set_lmode(m, 'month', D)
        m['lnum'] = 1
        self.assertEqual(L.list_days(m), 30)
        L.set_lnum(m, 100)
        self.assertEqual(m['lnum'], 12)

    def test_manual_and_stop_cell(self):
        m = L.new_med('a', D)
        L.set_lmode(m, 'manual', D)
        self.assertEqual(L.list_days(m), 0)    # تا عدد وارد نشود فعال نیست
        self.assertFalse(L.manual_ended(m, D + dt.timedelta(days=50)))
        L.set_ldays(m, '۱۰', D)
        self.assertEqual(m['ldays'], 10)
        self.assertTrue(L.listed(m, D + dt.timedelta(days=9)))
        self.assertFalse(L.listed(m, D + dt.timedelta(days=10)))
        self.assertTrue(L.manual_ended(m, D + dt.timedelta(days=10)))
        self.assertFalse(L.scheduled(m, D + dt.timedelta(days=10)))
        self.assertEqual(L.list_last_day(m), D + dt.timedelta(days=9))
        L.renew(m, D + dt.timedelta(days=20))
        self.assertTrue(L.listed(m, D + dt.timedelta(days=25)))
        L.set_ldays(m, '999', D)
        self.assertEqual(m['ldays'], 365)


class TestDue(unittest.TestCase):
    def test_due_and_summary(self):
        m = L.new_med('a', D)
        m['count'] = 2
        m['times'] = ['08:00', '20:00']
        L.normalize(m, D)
        now = dt.datetime(2026, 12, 12, 12, 0)
        taken = {}
        due = L.due_list([m], taken, now)
        self.assertEqual([x[1] for x in due], [0])
        total, done, late, nxt = L.day_summary([m], taken, now)
        self.assertEqual((total, done, late, nxt['time']), (2, 0, 1, '20:00'))
        taken[due[0][3]] = 1
        self.assertEqual(L.due_list([m], taken, now), [])
        self.assertEqual(L.day_summary([m], taken, now)[1], 1)


class TestStore(unittest.TestCase):
    def test_roundtrip_and_cleanup(self):
        p = os.path.join(tempfile.mkdtemp(), 'd.json')
        s = L.Store(p)
        m = L.new_med('داروی من', D)
        s.add(m)
        s.toggle(m['id'], '2026-12-12', 0)
        s.settings['nMsg'] = False
        s.settings['nSound'] = False        # هر دو خاموش مجاز نیست
        s.settings['lang'] = 'en'
        s.save()
        s2 = L.Store(p)
        s2.load()
        self.assertEqual(s2.meds[0]['name'], 'داروی من')
        self.assertTrue(s2.is_taken(m['id'], '2026-12-12', 0))
        self.assertTrue(s2.settings['nMsg'])
        self.assertEqual(s2.settings['lang'], 'en')
        s2.remove(m['id'])
        self.assertEqual(s2.taken, {})


class TestTones(unittest.TestCase):
    def test_five_tones(self):
        d = tempfile.mkdtemp()
        self.assertEqual(set(tones.TONES), set(L.TONE_IDS))
        lens = []
        for tid in L.TONE_IDS:
            self.assertTrue(os.path.getsize(tones.write_wav(tid, d)) > 1000)
            lens.append(tones.duration(tid))
        self.assertLess(lens[0], lens[3])
        self.assertGreater(lens[4], 5)


class TestAssets(unittest.TestCase):
    def test_files(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for n in ('icon.png', 'icon_foreground.png', 'icon_background.png', 'presplash.png',
                  'loading.png'):
            p = os.path.join(root, 'assets', n)
            self.assertTrue(os.path.getsize(p) > 2000, n)
        spec = open(os.path.join(root, 'buildozer.spec')).read()
        for n in ('icon.png', 'icon_foreground.png', 'icon_background.png', 'presplash.png'):
            self.assertIn('assets/' + n, spec)


class TestI18n(unittest.TestCase):
    def test_keys_used_exist_and_formats(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        used = set()
        for f in ('main.py', 'panels.py', 'widgets.py'):
            src = open(os.path.join(root, f), encoding='utf-8').read()
            used |= set(re.findall(r"\bt\('([a-z_0-9]+)'", src)) - {'tone_'}
        used |= {'tone_' + x for x in L.TONE_IDS} | {'tone_%s_d' % x for x in L.TONE_IDS}
        used |= {d + '_l' for d in L.DOSES} | set(L.DOSES)
        missing = [k for k in used if k not in i18n.STR]
        self.assertEqual(missing, [])
        for k, (fa, en) in i18n.STR.items():
            self.assertEqual(sorted(re.findall(r'\{\d\}', fa)),
                             sorted(re.findall(r'\{\d\}', en)), k)
            self.assertFalse(re.search(r'[؀-ۿ]', en) and k not in ('lang_fa', 'time_hint'), k)


if __name__ == '__main__':
    unittest.main()
