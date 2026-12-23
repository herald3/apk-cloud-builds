"""رنگ‌ها (همان رنگ‌های نسخهٔ وب)."""


def hx(h, a=1.0):
    h = h.lstrip('#')
    return (int(h[0:2], 16) / 255., int(h[2:4], 16) / 255., int(h[4:6], 16) / 255., a)


BG = hx('#F2F1EE')
SURF = hx('#FFFFFF')
SURF2 = hx('#F8F7F4')
INK = hx('#1E1B16')
MUTED = hx('#6A655B')
LINE = hx('#DCD9D2')
LINE_STRONG = hx('#B8B3A8')
ACCENT = hx('#F2E2AB')        # مصرف‌نشده (کم‌رنگ)
ACCENT_EDGE = hx('#C9A23A')
TAKEN = hx('#FFAF00')         # مصرف‌شده (پررنگ)
TAKEN_INK = hx('#1F1500')
STOP = hx('#B3261E')          # توقف / پایان دوره
LATE = hx('#A85A08')
BLACK = (0, 0, 0, 1)
WHITE = (1, 1, 1, 1)
GREEN = hx('#1F8A4C')         # دکمهٔ ثبت
TODAY = hx('#FFE9A0')         # ردیف امروز (حداکثر پررنگی چشمک)
TODAY_EDGE = hx('#E59A00')
SCRIM = (0, 0, 0, .45)
