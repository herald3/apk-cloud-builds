"""Run on a computer:  python -m unittest discover tests   (no Kivy needed)"""
import datetime as dt, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import core, icon_rules


class CoreTests(unittest.TestCase):
    def test_jalali_roundtrip(self):
        self.assertEqual(core.g2j(2026, 3, 21), (1405, 1, 1))
        self.assertEqual(core.j2g(1405, 8, 25), (2026, 11, 16))
        for y in range(1399, 1410):
            for m in range(1, 13):
                mi = core.month_info(y, m, "fa")
                self.assertEqual(core.view_of(mi["start"], "fa"), (y, m))
                self.assertIn(mi["days"], (29, 30, 31))

    def test_icons(self):
        cases = {"زیست فصل 4": "study", "ظرف شستن": "dishes", "جارو کردن": "broom", "کلاس گیتار": "guitar",
                 "قرار شام": "meal", "دوشنبه جلسه": "meeting", "غذا پختن": "cook", "رانندگی": "drive", "خوابیدن": "bed"}
        for text, want in cases.items():
            self.assertEqual(icon_rules.detect(text), want, text)

    def test_pick_selected(self):
        a, t = dt.date(2026, 12, 1), dt.date(2026, 12, 6)
        self.assertEqual(core.pick_selected("2026-12-20", a, 31, t), "2026-12-20")   # kept
        self.assertEqual(core.pick_selected("2026-11-02", a, 31, t), "2026-12-06")   # other month -> today
        self.assertEqual(core.pick_selected(None, a, 31, t), "2026-12-06")
        b = dt.date(2027, 1, 1)
        self.assertEqual(core.pick_selected("2026-12-06", b, 31, t), "2027-01-01")   # today not inside -> the 1st

    def test_store(self):
        d = tempfile.mkdtemp()
        s = core.Store(d)
        s.data["notes"]["k"] = "hi"
        self.assertTrue(s.save())
        self.assertEqual(core.Store(d).data["notes"]["k"], "hi")


if __name__ == "__main__":
    unittest.main()
