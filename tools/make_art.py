"""ساخت آیکن و صفحهٔ لودینگ به‌صورت وکتور (SVG) و رندر PNG با کیفیت بالا.
اجرا:  python3 make_art.py <پوشهٔ خروجی assets>
"""
import math
import os
import sys

from playwright.sync_api import sync_playwright

OUT = sys.argv[1] if len(sys.argv) > 1 else 'assets'
os.makedirs(OUT, exist_ok=True)


def capsule(a, r):
    """کپسول افقی به طول 2a و شعاع r، مرکز در مبدأ."""
    return ('M %g %g H %g A %g %g 0 0 1 %g %g H %g A %g %g 0 0 1 %g %g Z'
            % (-a + r, -r, a - r, r, r, a - r, r, -a + r, r, r, -a + r, -r))


# ------------------------------------------------------------------ کپسول قرمز (آیکن)
def red_capsule(size=1000, scale=1.0, bg=None, border=False):
    a, r = 400, 170           # نصف طول و شعاع
    s = 40                    # جای خط جداکنندهٔ دو نیمه
    cap = capsule(a, r)
    ink = '#1B1B1B'
    ow = 17                   # ضخامت خط دورِ کپسول
    split = 'M %g %g L %g %g Q %g 0 %g %g L %g %g' % (s, -r - 40, s, -r, s - 95, s, r, s, r + 40)
    red_area = ('M %g %g L %g %g Q %g 0 %g %g L %g %g L 520 %g L 520 %g Z'
                % (s, -r - 60, s, -r, s - 95, s, r, s, r + 60, r + 60, -r - 60))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 1000 1000">
<defs>
  <clipPath id="cap"><path d="{cap}"/></clipPath>
  <clipPath id="red"><path d="{red_area}"/></clipPath>
  <linearGradient id="gloss" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#FF5B3D" stop-opacity=".95"/><stop offset="1" stop-color="#FF5B3D" stop-opacity="0"/>
  </linearGradient>
</defs>
{f'<rect width="1000" height="1000" fill="{bg}"/>' if bg else ''}
<g transform="translate(500 500) rotate(-45) scale({scale})">
  {f'<path d="{cap}" fill="#fff" stroke="#fff" stroke-width="150" stroke-linejoin="round"/>' if border else ''}
  <g clip-path="url(#cap)">
    <!-- نیمهٔ سفید -->
    <rect x="-420" y="-200" width="840" height="400" fill="#D7D7D7"/>
    <path d="{capsule(a - 10, r - 38)}" transform="translate(-6 -20)" fill="#FFFFFF"/>
    <path d="M -380 150 Q -330 60 -250 70" fill="none" stroke="#fff" stroke-width="0"/>
    <!-- نیمهٔ قرمز -->
    <g clip-path="url(#red)">
      <rect x="-420" y="-200" width="840" height="400" fill="#C21A07"/>
      <path d="M {s - 60} 120 Q 200 70 520 -90 L 520 260 L {s - 60} 260 Z" fill="#AB0F00"/>
      <path d="M 120 {r + 4} H 250 A {r + 4} {r + 4} 0 0 0 {a + 8} 0" fill="none" stroke="#EA1B0B"
            stroke-width="62" stroke-linecap="round"/>
      <path d="M 250 {-r} A {r} {r} 0 0 1 {a} 0" fill="none" stroke="#E61A0A" stroke-width="30"/>
      <ellipse cx="330" cy="-108" rx="62" ry="30" fill="#F23A1C" opacity=".9"/>
      <ellipse cx="236" cy="-120" rx="22" ry="13" fill="#FF5B3D"/>
      <path d="M 190 -150 Q 330 -170 380 -60" fill="none" stroke="#F23A1C" stroke-width="14"
            stroke-linecap="round" opacity=".8"/>
    </g>
  </g>
  <!-- خط‌های دور و جداکننده (کامل و بسته) -->
  <path d="{split}" fill="none" stroke="{ink}" stroke-width="{ow}" stroke-linecap="butt" clip-path="url(#cap)"/>
  <path d="{cap}" fill="none" stroke="{ink}" stroke-width="{ow}" stroke-linejoin="round"/>
</g>
</svg>'''
    return svg


# ------------------------------------------------------------------ حلقهٔ لودینگ
OPACITY = [1.0, .90, .80, .70, .60, .51, .43, .36, .30, .25, .21, .17]   # دم محو شونده


def ring(size=1000, bg=None, sticker=True, frame=None, tail=None):
    """۱۲ کپسول روی دایره؛ نیمهٔ بیرونی پررنگ‌تر و نیمهٔ داخلی روشن‌تر؛ رنگ: قرمز کمرنگ.
    frame: 0..11 جای کپسول پررنگ (برای ساخت فریم‌های چرخش)."""
    R = 300                  # شعاع حلقه تا مرکز کپسول‌ها
    L, W = 160, 82           # طول و عرض هر کپسول
    outer, inner, ink = '#E8665E', '#F8C9C5', '#B3302B'
    ow = 7.5
    a, r = L / 2, W / 2
    cap = capsule(a, r)
    items = []
    head = 4 if frame is None else frame          # کپسول پررنگ: ساعت ۴
    for i in range(12):
        ang = i * 30                              # i=0 بالا (ساعت ۱۲)، ساعت‌گرد
        k = (head - i) % 12                       # فاصله از سر (خلاف ساعت‌گرد → کم‌رنگ‌تر)
        op = OPACITY[k]
        items.append(f'''<g transform="rotate({ang} 500 500) translate(500 {500 - R}) rotate(90)" opacity="{op}">
  <clipPath id="c{i}"><path d="{cap}"/></clipPath>
  <g clip-path="url(#c{i})">
    <rect x="{-a}" y="{-r}" width="{a}" height="{W}" fill="{outer}"/>
    <rect x="0" y="{-r}" width="{a}" height="{W}" fill="{inner}"/>
  </g>
  <path d="M 0 {-r} V {r}" stroke="{ink}" stroke-width="{ow}" fill="none"/>
  <path d="{cap}" fill="none" stroke="{ink}" stroke-width="{ow}" stroke-linejoin="round"/>
</g>''')
    sticker_svg = ''
    if sticker:
        edges = ''.join(
            f'<g transform="rotate({i * 30} 500 500) translate(500 {500 - R}) rotate(90)">'
            f'<path d="{cap}" fill="#fff" stroke="#fff" stroke-width="78" stroke-linejoin="round"/></g>'
            for i in range(12))
        sticker_svg = (f'<g filter="url(#sh)"><circle cx="500" cy="500" r="{R}" fill="#fff"/>{edges}</g>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 1000 1000">
<defs><filter id="sh" x="-10%" y="-10%" width="120%" height="120%">
<feDropShadow dx="0" dy="6" stdDeviation="9" flood-color="#6b5a58" flood-opacity=".22"/></filter></defs>
{f'<rect width="1000" height="1000" fill="{bg}"/>' if bg else ''}
{sticker_svg}
{''.join(items)}
</svg>'''


def page(svg, w, h, bg='transparent'):
    return f'<html><body style="margin:0;background:{bg};width:{w}px;height:{h}px;display:flex;align-items:center;justify-content:center">{svg}</body></html>'


def main():
    jobs = []
    # آیکن قدیمی (مربع کامل، پس‌زمینهٔ سفید)
    jobs.append(('icon.png', red_capsule(1024, 1.0, bg='#FFFFFF'), 1024, 1024, None))
    # آیکن تطبیقی اندروید: پیش‌زمینه (ناحیهٔ امن ~۶۶٪) و پس‌زمینه
    jobs.append(('icon_foreground.png', red_capsule(1024, .70), 1024, 1024, None))
    jobs.append(('icon_background.png',
                 '<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024"><rect width="1024" height="1024" fill="#FFFFFF"/></svg>',
                 1024, 1024, None))
    # کپسول بزرگ با لبهٔ استیکری (پیش‌نمایش/فروشگاه)
    jobs.append(('icon_store_512.png', red_capsule(512, 1.0, bg='#FFFFFF'), 512, 512, None))
    # لودینگ: حلقهٔ شفاف برای انیمیشن داخل برنامه
    jobs.append(('loading.png', ring(1024, sticker=True), 1024, 1024, None))
    # صفحهٔ شروع (presplash)
    pre = ring(1000, sticker=True)
    jobs.append(('presplash.png', f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 1080 1920"><rect width="1080" height="1920" fill="#F2F1EE"/><g transform="translate(40 460) scale(1)">{pre.split(">", 1)[1].rsplit("</svg>", 1)[0]}</g></svg>', 1080, 1920, None))
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, svg, w, h, bg in jobs:
            pg = b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=1)
            pg.set_content(page(svg, w, h, 'transparent'))
            pg.screenshot(path=os.path.join(OUT, name), omit_background=True)
            pg.close()
        b.close()
    print('ok', os.listdir(OUT))


if __name__ == '__main__':
    main()
