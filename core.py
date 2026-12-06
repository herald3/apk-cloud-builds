"""Mio Planner - pure-Python core (no Kivy imports, so it can be unit tested anywhere).

Dates are always stored as Gregorian ISO strings "YYYY-MM-DD". The Persian (Jalali)
calendar is only used for display and for building month grids.
"""
import calendar
import colorsys
import datetime as dt
import json
import os
import uuid

# --------------------------------------------------------------------------- calendars

def g2j(gy, gm, gd):
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = (355666 + (365 * gy) + ((gy2 + 3) // 4) - ((gy2 + 99) // 100)
            + ((gy2 + 399) // 400) + gd + g_d_m[gm - 1])
    jy = -1595 + (33 * (days // 12053))
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm = 1 + days // 31
        jd = 1 + days % 31
    else:
        jm = 7 + (days - 186) // 30
        jd = 1 + (days - 186) % 30
    return jy, jm, jd


def j2g(jy, jm, jd):
    jy += 1595
    days = (-355668 + (365 * jy) + ((jy // 33) * 8) + (((jy % 33) + 3) // 4) + jd
            + ((jm - 1) * 31 if jm < 7 else ((jm - 7) * 30) + 186))
    gy = 400 * (days // 146097)
    days %= 146097
    if days > 36524:
        days -= 1
        gy += 100 * (days // 36524)
        days %= 36524
        if days >= 365:
            days += 1
    gy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        gy += (days - 1) // 365
        days = (days - 1) % 365
    gd = days + 1
    leap = (gy % 4 == 0 and gy % 100 != 0) or gy % 400 == 0
    sal_a = [0, 31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    gm = 0
    for gm in range(0, 13):
        v = sal_a[gm]
        if gd <= v:
            break
        gd -= v
    return gy, gm, gd


MONTHS = {
    "en": ["January", "February", "March", "April", "May", "June", "July",
           "August", "September", "October", "November", "December"],
    "fa": ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", "مهر",
           "آبان", "آذر", "دی", "بهمن", "اسفند"],
}
MONTHS_SHORT_EN = [m[:3] for m in MONTHS["en"]]
WEEKDAYS = {
    # index 0 = first column of the grid
    "en": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
    "fa": ["ش", "ی", "د", "س", "چ", "پ", "ج"],
}
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def digits(s, lang):
    s = str(s)
    return s.translate(FA_DIGITS) if lang == "fa" else s


def cal_of(lang):
    return "jalali" if lang == "fa" else "gregorian"


def today():
    return dt.date.today()


def view_of(d, lang):
    """(year, month) of the date in the calendar used by this language."""
    if cal_of(lang) == "jalali":
        jy, jm, _ = g2j(d.year, d.month, d.day)
        return jy, jm
    return d.year, d.month


def day_of(d, lang):
    if cal_of(lang) == "jalali":
        return g2j(d.year, d.month, d.day)[2]
    return d.day


def month_info(y, m, lang):
    """Return dict(start=date, days=int, offset=int) for a month in the display calendar."""
    if cal_of(lang) == "jalali":
        a = dt.date(*j2g(y, m, 1))
        ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
        b = dt.date(*j2g(ny, nm, 1))
        days = (b - a).days
        offset = (a.weekday() + 2) % 7        # Saturday first
    else:
        a = dt.date(y, m, 1)
        days = calendar.monthrange(y, m)[1]
        offset = a.weekday()                  # Monday first
    return {"start": a, "days": days, "offset": offset}


def month_name(y, m, lang):
    return MONTHS["fa" if lang == "fa" else "en"][m - 1]


def month_key(y, m, lang):
    """Stable key for notes that belong to a whole month."""
    return month_info(y, m, lang)["start"].isoformat()


def fmt_date(d, lang, with_year=True):
    if cal_of(lang) == "jalali":
        jy, jm, jd = g2j(d.year, d.month, d.day)
        s = "%s %s" % (digits(jd, lang), MONTHS["fa"][jm - 1])
        return s + (" " + digits(jy, lang) if with_year else "")
    s = "%s %d" % (MONTHS_SHORT_EN[d.month - 1], d.day)
    return s + (", %d" % d.year if with_year else "")


def short_md(d, lang):
    """11/16 style, in the display calendar."""
    if cal_of(lang) == "jalali":
        _, jm, jd = g2j(d.year, d.month, d.day)
        return digits("%02d/%02d" % (jm, jd), lang)
    return "%02d/%02d" % (d.month, d.day)


# --------------------------------------------------------------------------- goals / colors

def goal_rgb(pct):
    """Progress bar color: orange -> yellow -> green (same curve as the web version)."""
    pct = max(0.0, min(100.0, float(pct)))
    h = 24 + (pct / 50) * 22 if pct < 50 else 46 + ((pct - 50) / 50) * 94
    light = 0.48 if pct < 50 else 0.46 if pct < 75 else 0.38
    r, g, b = colorsys.hls_to_rgb(h / 360.0, light, 0.85)
    return r, g, b


def pick_selected(sel_iso, start, days, today_d):
    """Which day is selected for a displayed month: keep it if it is inside, else today, else the 1st."""
    end = start + dt.timedelta(days=days)
    for cand in (sel_iso, today_d.isoformat(), start.isoformat()):
        try:
            if cand and start <= dt.date.fromisoformat(cand) < end:
                return cand
        except ValueError:
            continue
    return start.isoformat()


def theme(hue, dark):
    """Return a dict of RGBA tuples derived from the chosen hue."""
    def hsl(h, s, l):
        r, g, b = colorsys.hls_to_rgb((h % 360) / 360.0, l, s)
        return (r, g, b, 1)
    if dark:
        return {
            "bg": hsl(hue, .22, .09), "surface": hsl(hue, .20, .14), "soft": hsl(hue, .22, .20),
            "line": hsl(hue, .20, .27), "ink": hsl(hue, .15, .93), "muted": hsl(hue, .10, .68),
            "accent": hsl(hue, .55, .50), "strong": hsl(hue, .55, .42), "on_strong": (1, 1, 1, 1),
        }
    return {
        "bg": hsl(hue, .45, .96), "surface": (1, 1, 1, 1), "soft": hsl(hue, .50, .91),
        "line": hsl(hue, .35, .85), "ink": hsl(hue, .45, .13), "muted": hsl(hue, .17, .38),
        "accent": hsl(hue, .55, .42), "strong": hsl(hue, .65, .26), "on_strong": (1, 1, 1, 1),
    }


# --------------------------------------------------------------------------- storage

TX_TYPES = ["income", "withdraw", "purchase", "saving"]


def uid():
    return uuid.uuid4().hex[:10]


def sample_data(lang="en"):
    t = today()
    d = lambda n: (t + dt.timedelta(days=n)).isoformat()
    fa = lang == "fa"
    plans = [
        dict(id=uid(), date=d(0), time="08:00", title="باشگاه" if fa else "Gym: strength training", note="", done=False),
        dict(id=uid(), date=d(0), time="18:30", title="خرید میوه و غذایی" if fa else "Grocery run", note="", done=False),
        dict(id=uid(), date=d(1), time="09:30", title="نوبت دکتر" if fa else "Doctor appointment", note="", done=False),
        dict(id=uid(), date=d(2), time="16:00", title="زیست فصل ۴" if fa else "Biology chapter 4", note="", done=False),
        dict(id=uid(), date=d(4), time="20:00", title="شام با دوستان" if fa else "Dinner with friends", note="", done=False),
    ]
    goals = [
        dict(id=uid(), name="خواندن ۱۲ کتاب" if fa else "Read 12 books", target=12, current=5, unit="کتاب" if fa else "books"),
        dict(id=uid(), name="دویدن ۱۰۰ کیلومتر" if fa else "Run 100 km", target=100, current=42, unit="km"),
    ]
    first = t.replace(day=1).isoformat()
    tx = [
        dict(id=uid(), date=first, desc="حقوق" if fa else "Salary", amount=3200, type="income"),
        dict(id=uid(), date=first, desc="اجاره" if fa else "Rent", amount=900, type="purchase"),
        dict(id=uid(), date=first, desc="پس‌انداز" if fa else "Emergency fund", amount=400, type="saving"),
    ]
    return {"plans": plans, "goals": goals, "tx": tx, "notes": {}, "marks": {d(3): 3, d(5): 1}}


DEFAULT_SETTINGS = {"lang": "en", "hue": 140, "dark": False, "currency": "$"}


class Store:
    """Tiny JSON-file store. Every setter writes through and reports success."""

    def __init__(self, folder):
        self.folder = folder
        self.fd = os.path.join(folder, "mio_data.json")
        self.fs = os.path.join(folder, "mio_settings.json")
        self.settings = dict(DEFAULT_SETTINGS)
        self.data = None
        self.load()

    def _read(self, path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None

    def _write(self, path, obj):
        try:
            os.makedirs(self.folder, exist_ok=True)
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(obj, f, ensure_ascii=False)
            os.replace(tmp, path)      # atomic: never leaves a half-written file
            return True
        except Exception:
            return False

    def load(self):
        s = self._read(self.fs)
        if isinstance(s, dict):
            self.settings.update({k: s[k] for k in DEFAULT_SETTINGS if k in s})
        d = self._read(self.fd)
        if not isinstance(d, dict):
            d = sample_data(self.settings["lang"])
            self._write(self.fd, d)
        for k, v in (("plans", []), ("goals", []), ("tx", []), ("notes", {}), ("marks", {})):
            d.setdefault(k, v)
        self.data = d

    def save(self):
        return self._write(self.fd, self.data)

    def save_settings(self):
        return self._write(self.fs, self.settings)

    def restore_sample(self):
        self.data = sample_data(self.settings["lang"])
        return self.save()

    # ---- queries
    def plans_on(self, iso):
        return sorted((p for p in self.data["plans"] if p["date"] == iso),
                      key=lambda p: (p.get("time") or "99:99", p["title"]))

    def tx_in_range(self, a, b):
        return [x for x in self.data["tx"] if a <= x["date"] < b]

    @staticmethod
    def totals(txs):
        t = {k: 0.0 for k in TX_TYPES}
        for x in txs:
            k = "purchase" if x["type"] == "expense" else x["type"]
            if k in t:
                t[k] += float(x["amount"])
        return t


def money(v, cur="$", lang="en"):
    v = float(v)
    s = ("%d" % v) if abs(v - round(v)) < 1e-9 else ("%.2f" % v).rstrip("0").rstrip(".")
    s = "{:,}".format(int(s)) if s.lstrip("-").isdigit() else s
    return digits(cur + s, lang)
