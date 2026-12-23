"""اجرای کد ساخت رابط با Kivy ساختگی: هر دو زبان، همهٔ جریان‌های اصلی. (فقط خطای پایتونی را می‌گیرد، نه ظاهر.)"""
import datetime as dt
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import fake_kivy
fake_kivy.install()

import i18n  # noqa: E402
import logic as L  # noqa: E402
import main as M  # noqa: E402
import panels as P  # noqa: E402


class Smoke(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        M.MedTrackerApp.user_data_dir = self.d
        i18n.set_lang('fa')
        self.app = M.MedTrackerApp()

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def flow(self, lang):
        app = self.app
        app.build()
        app.on_start = app.on_start      # فقط وجود
        if lang == 'en':
            app.set_lang('en')
        self.assertEqual(i18n.LANG, lang)
        # شروع خالی: جدول محو و کارت وسط
        self.assertFalse(app.store.meds)
        app.panel.name_in.ti.text = ''
        app.panel.add_med()                      # نام خالی: چیزی اضافه نمی‌شود
        self.assertFalse(app.store.meds)
        for name in ('Aspirin', 'استامینوفن', 'B12'):
            app.panel.name_in.ti.text = name
            app.panel.name_in.value = name
            app.panel.add_med()
        self.assertEqual(len(app.store.meds), 3)
        self.assertTrue(app.drawer_open)
        # فرم هر دارو را در همهٔ حالت‌ها بساز
        for m in app.store.meds:
            card = P.MedCard(app, m, app.panel)
            app.ui_open.add(m['id'])
            for kind in L.KINDS:
                card.set_kind(kind)
                card.change_count(1)
                card.on_time(0, '09:30')
                card.set_dose(0, 'three')
                card.set_weekday(3)
                for mode in L.LMODES:
                    card.set_lmode(mode)
                    card.on_lnum(1)
                    card.on_ldays('10')
            card.set_every(6)
            card.start_edit()
            card.name_in.ti.text = m['name']
            card.save_name()
            card.ask_del()
            card._cancel_del()
            card._sum()
            card.done()
        app.panel.rebuild()
        app.show_old = True
        app.panel.rebuild()
        # جدول، هفته‌ها، سبک هاشور، تیک‌زدن
        for w in (-1, 1, 0):
            app.move_week(w)
        app.set_off('solid')
        app.set_off('hatch')
        app.refresh_table()
        m0 = app.store.meds[0]
        app.on_slot(m0['id'], L.d2s(app.today), 0)
        app.on_slot(m0['id'], L.d2s(app.today), 0)
        # اعلان
        app.open_notif()
        ns = P.NotifSettings(app)
        ns.power(True)
        ns.toggle_snd()
        ns.toggle_msg()
        ns.set_tone('long')
        ns.set_size('wide')
        ns.power(False)
        app.store.settings['remind'] = 'on'
        app.store.settings['nSound'] = True
        app.store.settings['nMsg'] = True
        app._tick(0)
        app.check_alarms()
        app.refresh_tray()
        app.open_info(app.store.meds[0])
        app.close_drawer()
        app.open_drawer()
        # حذف همه -> برگشت به حالت اول
        for m in list(app.store.meds):
            app.panel.delete(m['id'])
        self.assertFalse(app.store.meds)
        self.assertFalse(app.drawer_open)

    def test_fa(self):
        self.flow('fa')

    def test_en(self):
        self.flow('en')

    def test_wiki_ui(self):
        import wiki
        import wiki_ui
        app = self.app
        app.build()
        app.panel.name_in.ti.text = 'Aspirin'
        app.panel.add_med()
        med = app.store.meds[0]
        calls = []
        wiki_ui.kivy_fetch = lambda url, ok, err: calls.append((url, ok, err))
        cont = P.BoxLayout(orientation='vertical')
        for lang in ('fa', 'en'):
            i18n.set_lang(lang)
            calls.clear()
            wiki_ui.fill(cont, med, app)
            self.assertEqual(len(calls), 1)               # جست‌وجو
            calls[0][1]({'query': {'search': [{'title': 'Aspirin', 'snippet': ''},
                                              {'title': 'Salicylic acid', 'snippet': ''}]}})
            self.assertEqual(len(calls), 2)               # دریافت مقاله
            calls[1][1]({'query': {'pages': [{'title': 'Aspirin',
                                              'extract': 'Intro.\n== Uses ==\nPain.'}]}})
            wiki_ui.fill(cont, med, app)                  # بار دوم: از کش
            wiki_ui.fill(cont, dict(med, name='zzz'), app)
            calls[-1][2]('offline')                       # خطا -> دکمهٔ تلاش دوباره
            iron = dict(med, name='قرص آهن', id='iron1')
            wiki_ui.fill(cont, iron, app)
            calls[-1][2]('offline')                       # آفلاین هم مدل‌های آهن را نشان بده
            items = wiki_ui.variant_items(iron)
            self.assertTrue(any(k == 'card' for k, _v in items))
            its, types = wiki_ui.article_items({'text': 'Intro.\n== Uses ==\nA\n== Dosage ==\nB', 'lang': 'en'}, med)
            self.assertEqual([k for k, _v in its][:1], ['group'])
            self.assertEqual(len(types), 1)
            app.open_info(med)
        i18n.set_lang('fa')

    def test_persist_roundtrip(self):
        app = self.app
        app.build()
        app.panel.name_in.ti.text = 'X'
        app.panel.add_med()
        app.store.settings['lang'] = 'en'
        app.store.save()
        s = L.Store(os.path.join(self.d, 'data2.json'))
        s.load()
        self.assertEqual([m['name'] for m in s.meds], ['X'])
        self.assertEqual(s.settings['lang'], 'en')


if __name__ == '__main__':
    unittest.main()
