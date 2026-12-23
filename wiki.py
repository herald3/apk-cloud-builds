"""اتصال به ویکی‌پدیا (MediaWiki API): جست‌وجوی نام دارو و دریافت متن کامل مقاله.
منطق بدون Kivy است؛ درخواست شبکه با تابع `fetch(url, ok, err)` تزریق می‌شود (در برنامه: UrlRequest)."""
import json
import os
import re
import time
import urllib.parse

UA = 'MedicationNotebook/2.0 (Android Kivy app; personal use)'
TTL = 30 * 24 * 3600
MAX_CHARS = 40000

SKIP = {
    'fa': {'منابع', 'پانویس', 'یادداشت‌ها', 'یادداشت', 'پیوند به بیرون', 'پیوندهای بیرونی',
           'جستارهای وابسته', 'کتاب‌نامه', 'نگارخانه', 'پیوند‌های بیرونی', 'منابع و مآخذ'},
    'en': {'references', 'external links', 'see also', 'further reading', 'notes', 'bibliography',
           'footnotes', 'sources', 'citations', 'gallery'},
}


def host(lang):
    return 'en' if lang == 'en' else 'fa'


def _q(d):
    return urllib.parse.urlencode(d, quote_via=urllib.parse.quote)


def search_url(lang, query, n=5):
    return 'https://%s.wikipedia.org/w/api.php?%s' % (host(lang), _q({
        'action': 'query', 'format': 'json', 'formatversion': '2', 'list': 'search',
        'srsearch': query, 'srlimit': str(n), 'srprop': 'snippet', 'srnamespace': '0'}))


def extract_url(lang, title):
    return 'https://%s.wikipedia.org/w/api.php?%s' % (host(lang), _q({
        'action': 'query', 'format': 'json', 'formatversion': '2', 'prop': 'extracts',
        'explaintext': '1', 'redirects': '1', 'titles': title}))


def page_url(lang, title):
    return 'https://%s.wikipedia.org/wiki/%s' % (host(lang), urllib.parse.quote(title.replace(' ', '_')))


def _tags(s):
    return re.sub(r'<[^>]+>', '', s or '').replace('&quot;', '"').replace('&amp;', '&')


def parse_search(data):
    """-> [{'title', 'snippet'}]"""
    try:
        items = data['query']['search']
    except (KeyError, TypeError):
        return []
    return [{'title': i.get('title', ''), 'snippet': _tags(i.get('snippet', ''))}
            for i in items if i.get('title')]


def parse_extract(data):
    """-> (title, text) یا None اگر صفحه نبود/خالی بود"""
    try:
        pages = data['query']['pages']
    except (KeyError, TypeError):
        return None
    for p in pages if isinstance(pages, list) else pages.values():
        if p.get('missing') or not (p.get('extract') or '').strip():
            continue
        return p.get('title', ''), p['extract'].strip()
    return None


_H = re.compile(r'^(={2,6})\s*(.+?)\s*\1\s*$')


def sections(text, lang='fa'):
    """متن ساده ← [(سطح, عنوان, [پاراگراف‌ها])]. سطح 0 = مقدمه. بخش‌های منابع و پیوندها حذف می‌شوند."""
    skip = SKIP[host(lang)]
    out = [[0, '', []]]
    total = 0
    skipping = False
    for line in text.replace('\r', '').split('\n'):
        line = line.strip()
        if not line:
            continue
        m = _H.match(line)
        if m:
            level, head = len(m.group(1)) - 1, m.group(2)
            skipping = head.strip().lower() in skip or head.strip() in skip
            if not skipping:
                out.append([level, head, []])
            continue
        if skipping:
            continue
        total += len(line)
        if total > MAX_CHARS:
            break
        out[-1][2].append(line)
    return [(l, h, ps) for l, h, ps in out if ps]


class Cache:
    def __init__(self, path):
        self.path = path
        self.d = {}
        try:
            with open(path, encoding='utf-8') as f:
                self.d = json.load(f)
        except (OSError, ValueError):
            self.d = {}

    @staticmethod
    def key(kind, lang, s):
        return '%s|%s|%s' % (kind, host(lang), s.strip().lower())

    def get(self, key, ttl=TTL):
        e = self.d.get(key)
        if e and time.time() - e.get('t', 0) < ttl:
            return e['v']
        return None

    def get_stale(self, key):
        e = self.d.get(key)
        return e['v'] if e else None

    def put(self, key, v):
        self.d[key] = {'t': time.time(), 'v': v}
        if len(self.d) > 60:      # قدیمی‌ترین‌ها را دور بریز
            for k in sorted(self.d, key=lambda k: self.d[k]['t'])[:len(self.d) - 60]:
                del self.d[k]
        try:
            os.makedirs(os.path.dirname(self.path) or '.', exist_ok=True)
            with open(self.path + '.tmp', 'w', encoding='utf-8') as f:
                json.dump(self.d, f, ensure_ascii=False)
            os.replace(self.path + '.tmp', self.path)
        except OSError:
            pass


def lookup(name, lang, fetch, cache, on_result, on_error, title=None):
    """نام دارو را در ویکی‌پدیا پیدا می‌کند.
    on_result(dict(lang, title, text, alts, url, cached)) / on_result(None) = پیدا نشد / on_error(msg)
    title: عنوان مقاله‌ای که قبلاً انتخاب شده (جست‌وجو را رد می‌کند)."""
    name = (name or '').strip()
    if not name:
        on_result(None)
        return

    def get_page(lg, ttl_title, alts):
        ck = Cache.key('page', lg, ttl_title)
        hit = cache.get(ck)
        if hit:
            on_result(dict(hit, alts=alts, cached=True))
            return

        def ok(data):
            r = parse_extract(data)
            if not r:
                on_result(None)
                return
            t, text = r
            val = {'lang': host(lg), 'title': t, 'text': text, 'url': page_url(lg, t)}
            cache.put(ck, val)
            on_result(dict(val, alts=alts, cached=False))

        def fail(msg):
            old = cache.get_stale(ck)
            if old:
                on_result(dict(old, alts=alts, cached=True))
            else:
                on_error(msg)
        fetch(extract_url(lg, ttl_title), ok, fail)

    if title:
        get_page(lang, title, [])
        return

    def search(lg, then_en):
        sk = Cache.key('search', lg, name)
        hit = cache.get(sk)

        def done(res):
            if res:
                get_page(lg, res[0]['title'], [r['title'] for r in res[1:]])
            elif then_en:
                search('en', False)
            else:
                on_result(None)
        if hit is not None:
            done(hit)
            return

        def ok(data):
            res = parse_search(data)
            if res:
                cache.put(sk, res)
            done(res)

        def fail(msg):
            old = cache.get_stale(sk)
            if old:
                done(old)
            else:
                on_error(msg)
        fetch(search_url(lg, name), ok, fail)

    search(host(lang), host(lang) == 'fa')


# ------------------------------------------------------------------ دسته‌بندی بخش‌ها
GROUPS = ('about', 'uses', 'effects', 'warnings', 'other', 'types')
# ترتیب بررسی مهم است: «منع مصرف» و «مقدار مصرف» پیش از «مصرف» عمومی.
_PAT = [
    ('effects', {'en': r'adverse|side[- ]?effects?|undesirable', 'fa': r'عوارض|عارضه|اثرات جانبی|اثرات نامطلوب'}),
    ('warnings', {'en': r'contraindic|precaution|interaction|pregnan|breast|lactation|overdose|warning|safety|poison|toxic|special population',
                  'fa': r'تداخل|منع مصرف|موارد منع|احتیاط|بارداری|شیردهی|مسمومیت|مصرف بیش|هشدار|ایمنی|سمیت'}),
    ('types', {'en': r'\bdos(?:e|es|age|ing)\b|formulation|\bforms?\b|preparation|brand|\btypes?\b|available|\bsalts\b|products|trade name|administration',
               'fa': r'دوز|مقدار مصرف|اشکال|شکل‌های|شکل دارویی|فرآورده|فراورده|نام تجاری|نام‌های تجاری|انواع|نحوه مصرف|طرز مصرف|روش مصرف|مکمل'}),
    ('uses', {'en': r'medical use|\buses?\b|indication|therapeutic|benefit|clinical|treatment|function|\brole\b|deficien',
              'fa': r'کاربرد|موارد مصرف|مصرف|فواید|درمان|کارکرد|نقش|کمبود|اندیکاسیون'}),
]
_RX = {(g, l): re.compile(p, re.I) for g, d in _PAT for l, p in d.items()}


def group_of(heading, lang='fa'):
    """گروه یک تیتر یا None اگر به هیچ گروهی نخورد."""
    h = host(lang)
    for g, _d in _PAT:
        if _RX[(g, h)].search(heading):
            return g
    return None


def categorize(secs, lang='fa'):
    """[(سطح, تیتر, پاراگراف‌ها)] -> [(گروه, [(سطح, تیتر, پاراگراف‌ها)])] به ترتیب GROUPS.
    مقدمه = about. زیربخش‌های بی‌تطبیق (سطح ۳ به بعد) به گروه بخش اصلی خود می‌پیوندند؛ بخش اصلی بی‌تطبیق = other."""
    buckets = {g: [] for g in GROUPS}
    cur = 'other'
    for level, head, paras in secs:
        if level == 0:
            buckets['about'].append((level, head, paras))
            continue
        g = group_of(head, lang)
        if g is None:
            g = cur if level >= 3 else 'other'
        if level <= 2:
            cur = g
        buckets[g].append((level, head, paras))
    return [(g, buckets[g]) for g in GROUPS if buckets[g]]
