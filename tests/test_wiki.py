import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import wiki  # noqa: E402

SEARCH = {'query': {'search': [
    {'title': 'پاراستامول', 'snippet': 'یک <span class="searchmatch">مسکن</span> و تب‌بر'},
    {'title': 'استامینوفن (ابهام‌زدایی)', 'snippet': ''},
    {'title': 'مسکن', 'snippet': ''}]}}
EXTRACT = {'query': {'pages': [{'pageid': 1, 'title': 'پاراستامول', 'extract':
    'پاراستامول دارویی است.\n\nدومین بند مقدمه.\n\n== موارد مصرف ==\nتب‌بر و مسکن.\n'
    '=== دوز ===\nمطابق دستور پزشک.\n== منابع ==\nمنبع ۱\n== پیوند به بیرون ==\nلینک\n'}]}}


def make_fetch(routes, log):
    def fetch(url, ok, err):
        log.append(url)
        for key, val in routes.items():
            if key in url:
                (err if isinstance(val, str) else ok)(val)
                return
        err('no route')
    return fetch


class TestParse(unittest.TestCase):
    def test_urls(self):
        u = wiki.search_url('fa', 'استامینوفن')
        self.assertTrue(u.startswith('https://fa.wikipedia.org/w/api.php?'))
        self.assertIn('list=search', u)
        self.assertIn('%D8%A7', u)            # درصدی‌شدن فارسی
        self.assertTrue(wiki.extract_url('en', 'Aspirin').startswith('https://en.wikipedia.org/'))
        self.assertEqual(wiki.page_url('en', 'Folic acid'), 'https://en.wikipedia.org/wiki/Folic_acid')

    def test_search_and_extract(self):
        res = wiki.parse_search(SEARCH)
        self.assertEqual(res[0]['title'], 'پاراستامول')
        self.assertNotIn('<', res[0]['snippet'])
        self.assertEqual(wiki.parse_search({}), [])
        t, text = wiki.parse_extract(EXTRACT)
        self.assertEqual(t, 'پاراستامول')
        self.assertIsNone(wiki.parse_extract({'query': {'pages': [{'missing': True, 'title': 'x'}]}}))

    def test_sections_skip_refs(self):
        secs = wiki.sections(EXTRACT['query']['pages'][0]['extract'], 'fa')
        heads = [h for _l, h, _p in secs]
        self.assertEqual(heads, ['', 'موارد مصرف', 'دوز'])
        self.assertEqual(len(secs[0][2]), 2)
        en = wiki.sections('Intro.\n== Uses ==\nA\n== References ==\nB\n== See also ==\nC', 'en')
        self.assertEqual([h for _l, h, _p in en], ['', 'Uses'])

    def test_long_text_capped(self):
        text = '\n'.join('x' * 1000 for _ in range(100))
        total = sum(len(p) for _l, _h, ps in wiki.sections(text, 'fa') for p in ps)
        self.assertLessEqual(total, wiki.MAX_CHARS)


class TestCategorize(unittest.TestCase):
    def test_order_and_inheritance(self):
        x = [(0, '', ['a']), (2, 'Medical uses', ['u']), (3, 'Anemia', ['an']),
             (2, 'Adverse effects', ['ae']), (2, 'Dosage', ['d']), (3, 'Oral', ['o']),
             (2, 'History', ['h']), (2, 'Information', ['i'])]
        g = wiki.categorize(x, 'en')
        self.assertEqual([k for k, _ in g], ['about', 'uses', 'effects', 'other', 'types'])
        d = dict(g)
        self.assertEqual([h for _l, h, _p in d['uses']], ['Medical uses', 'Anemia'])
        self.assertEqual([h for _l, h, _p in d['types']], ['Dosage', 'Oral'])
        self.assertIn('Information', [h for _l, h, _p in d['other']])   # «form» داخل «Information» نیست

    def test_persian(self):
        y = [(0, '', ['a']), (2, 'موارد مصرف', ['u']), (3, 'دوز', ['d']), (2, 'عوارض جانبی', ['e']),
             (2, 'منع مصرف', ['w']), (2, 'تاریخچه', ['h'])]
        d = dict(wiki.categorize(y, 'fa'))
        self.assertEqual([h for _l, h, _p in d['types']], ['دوز'])
        self.assertEqual([h for _l, h, _p in d['warnings']], ['منع مصرف'])
        self.assertEqual([h for _l, h, _p in d['uses']], ['موارد مصرف'])


class TestVariants(unittest.TestCase):
    def test_iron(self):
        import knowledge
        v = knowledge.find_variants('قرص آهن')
        self.assertEqual(len(v), 1)
        names = [n[1] for n, _d in v[0]['rows']]
        self.assertEqual(names[:3], ['Ferrous sulfate', 'Ferrous fumarate', 'Ferrous gluconate'])
        txt = ' '.join(d[1] for _n, d in v[0]['rows'])
        for must in ('20%', '65 mg', '33%', '106 mg', '12%', '27 mg'):
            self.assertIn(must, txt)
        self.assertEqual(knowledge.find_variants('استامینوفن'), [])
        self.assertEqual(knowledge.find_variants(''), [])


class TestLookup(unittest.TestCase):
    def setUp(self):
        self.cache = wiki.Cache(os.path.join(tempfile.mkdtemp(), 'c.json'))

    def run_lookup(self, routes, lang='fa', title=None, name='استامینوفن'):
        out, log = [], []
        wiki.lookup(name, lang, make_fetch(routes, log), self.cache,
                    lambda r: out.append(('ok', r)), lambda m: out.append(('err', m)), title=title)
        return out, log

    def test_happy_path_then_cache(self):
        routes = {'list=search': SEARCH, 'prop=extracts': EXTRACT}
        out, log = self.run_lookup(routes)
        kind, r = out[0]
        self.assertEqual((kind, r['title']), ('ok', 'پاراستامول'))
        self.assertEqual(r['alts'], ['استامینوفن (ابهام‌زدایی)', 'مسکن'])
        self.assertFalse(r['cached'])
        self.assertEqual(len(log), 2)
        out2, log2 = self.run_lookup({})                      # بدون اینترنت: از کش
        self.assertEqual(out2[0][0], 'ok')
        self.assertTrue(out2[0][1]['cached'])
        self.assertEqual(log2, [])

    def test_saved_title_skips_search(self):
        out, log = self.run_lookup({'prop=extracts': EXTRACT}, title='پاراستامول')
        self.assertEqual(out[0][0], 'ok')
        self.assertEqual(len(log), 1)

    def test_fa_falls_back_to_en(self):
        routes = {'fa.wikipedia.org': {'query': {'search': []}},
                  'en.wikipedia.org/w/api.php?action=query&format=json&formatversion=2&list=search': SEARCH,
                  'en.wikipedia.org/w/api.php?action=query&format=json&formatversion=2&prop=extracts': EXTRACT}
        out, log = self.run_lookup(routes, name='Aspirin')
        self.assertEqual(out[0][0], 'ok')
        self.assertEqual(out[0][1]['lang'], 'en')

    def test_not_found_and_errors(self):
        out, _ = self.run_lookup({'wikipedia.org': {'query': {'search': []}}})
        self.assertEqual(out, [('ok', None)])
        out, _ = self.run_lookup({'wikipedia.org': 'http'})
        self.assertEqual(out[0][0], 'err')
        out, _ = self.run_lookup({}, name='  ')
        self.assertEqual(out, [('ok', None)])

    def test_stale_cache_used_when_offline(self):
        self.run_lookup({'list=search': SEARCH, 'prop=extracts': EXTRACT})
        for e in self.cache.d.values():
            e['t'] = 0                                          # منقضی
        out, _ = self.run_lookup({'wikipedia.org': 'http'})
        self.assertEqual(out[0][0], 'ok')
        self.assertTrue(out[0][1]['cached'])


if __name__ == '__main__':
    unittest.main()
