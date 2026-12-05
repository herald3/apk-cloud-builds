import datetime as dt
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import jalali as J  # noqa: E402
import logic as L  # noqa: E402


class T(unittest.TestCase):
    def test_jalali(self):
        self.assertEqual(J.to_jalali(dt.date(2021, 3, 21)), (1400, 1, 1))
        self.assertEqual(J.to_jalali(dt.date(2026, 12, 5)), (1405, 9, 14))
        self.assertEqual(J.to_jalali(dt.date(2024, 3, 20)), (1403, 1, 1))
        self.assertEqual(J.to_jalali(dt.date(2025, 3, 21)), (1404, 1, 1))

    def test_weekday(self):
        self.assertEqual(J.weekday_index(dt.date(2026, 12, 5)), 0)  # شنبه
        self.assertEqual(J.weekday_index(dt.date(2026, 12, 11)), 6)  # جمعه
        self.assertEqual(J.week_start(dt.date(2026, 12, 9)), dt.date(2026, 12, 5))

    def test_time(self):
        self.assertEqual(L.norm_time('8'), '08:00')
        self.assertEqual(L.norm_time('۰۸:۳۰'), '08:30')
        self.assertEqual(L.norm_time('25:00'), '')
        self.assertEqual(L.norm_time(''), '')
        self.assertEqual(L.to_min('01:30'), 90)

    def test_slots(self):
        m = L.new_med(kind='every', every=8, time='06:00')
        self.assertEqual(L.slots_for(m), [360, 840, 1320])
        self.assertEqual(len(L.slots_for(L.new_med(kind='every', every=3))), 8)
        self.assertEqual(L.slots_for(L.new_med(kind='daily')), [None])

    def test_alt_staggered(self):
        s = '2026-12-01'
        a = L.new_med(kind='alt', start=s)
        b = L.new_med(kind='alt', start=s)
        meds = [a, b]
        for i in range(10):
            d = dt.date(2026, 12, 1) + dt.timedelta(days=i)
            self.assertNotEqual(L.scheduled(a, d, meds), L.scheduled(b, d, meds))

    def test_alt_anchor(self):
        a = L.new_med(kind='alt', start='2026-12-01', anchor='2026-12-02')
        self.assertTrue(L.scheduled(a, dt.date(2026, 12, 4), [a]))
        self.assertFalse(L.scheduled(a, dt.date(2026, 12, 5), [a]))

    def test_course_and_stop(self):
        m = L.new_med(kind='daily', start='2026-12-01', days=3)
        self.assertEqual(L.course(m, dt.date(2026, 11, 30)), 'before')
        self.assertEqual(L.course(m, dt.date(2026, 12, 3)), 'active')
        self.assertEqual(L.course(m, dt.date(2026, 12, 4)), 'ended')
        m2 = L.new_med(kind='daily', start='2026-12-01', stopped='2026-12-05')
        self.assertEqual(L.course(m2, dt.date(2026, 12, 4)), 'active')
        self.assertEqual(L.course(m2, dt.date(2026, 12, 5)), 'ended')

    def test_weekly(self):
        m = L.new_med(kind='weekly', weekday=0, start='2026-11-01')
        self.assertTrue(L.scheduled(m, dt.date(2026, 12, 5)))
        self.assertFalse(L.scheduled(m, dt.date(2026, 12, 6)))

    def test_due_and_store(self):
        m = L.new_med(kind='daily', time='08:00', start='2026-12-01')
        now = dt.datetime(2026, 12, 5, 8, 10)
        self.assertEqual(len(L.due_list([m], {}, now)), 1)
        self.assertEqual(len(L.due_list([m], {}, dt.datetime(2026, 12, 5, 11, 0))), 0)
        p = os.path.join(tempfile.mkdtemp(), 'd.json')
        s = L.Store(p)
        s.put(m)
        s.toggle('2026-12-05', m['id'], 0)
        self.assertEqual(len(L.due_list(s.meds, s.taken, now)), 0)
        s2 = L.Store(p)
        s2.load()
        self.assertTrue(s2.is_taken('2026-12-05', m['id'], 0))
        s2.remove(m['id'])
        self.assertEqual(s2.meds, [])

    def test_summary(self):
        self.assertIn('هر 8 ساعت', L.summary(L.new_med(kind='every', every=8, days=10)))


if __name__ == '__main__':
    unittest.main()
