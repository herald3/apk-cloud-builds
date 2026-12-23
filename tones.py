"""۵ صدای اعلان: ساخت فایل WAV در اولین استفاده و پخش با SoundLoader (بدون وابستگی به فایل صوتی)."""
import math
import os
import struct
import wave

RATE = 22050


def _rep(n, gap, f1, f2, dur, typ, vol):
    return [(f2 if i % 2 else f1, i * gap, dur, typ, vol) for i in range(n)]


# (فرکانس, شروع, مدت, نوع موج, بلندی)
TONES = {
    'short': {'seq': [(880, 0, .18, 'sine', .3)], 'vib': [120]},
    'double': {'seq': [(784, 0, .15, 'sine', .3), (988, .22, .18, 'sine', .3)],
               'vib': [120, 80, 120]},
    'bell': {'seq': [(1047, 0, .5, 'sine', .3), (1319, .28, .6, 'sine', .3),
                     (1568, .56, .95, 'sine', .3)], 'vib': [200]},
    'alarm': {'seq': _rep(5, .4, 880, 880, .22, 'square', .16),
              'vib': [250, 120, 250, 120, 250]},
    'long': {'seq': _rep(12, .5, 820, 1040, .36, 'square', .2),
             'vib': [400, 150, 400, 150, 400, 150, 400]},
}


def duration(tid):
    return max(s[1] + s[2] for s in TONES[tid]['seq']) + .1


def synth(tid):
    """نمونه‌های 16 بیتی (لیست int)."""
    seq = TONES[tid]['seq']
    n = int(duration(tid) * RATE)
    buf = [0.0] * n
    for f, t0, dur, typ, vol in seq:
        a = int(t0 * RATE)
        m = int(dur * RATE)
        ramp = int(.03 * RATE)
        for i in range(m):
            if a + i >= n:
                break
            ph = 2 * math.pi * f * i / RATE
            v = math.sin(ph) if typ == 'sine' else (1.0 if math.sin(ph) >= 0 else -1.0)
            env = min(1.0, i / ramp) if i < ramp else max(0.0, (m - i) / max(1, m - ramp))
            buf[a + i] += v * vol * env
    return [int(max(-1, min(1, x)) * 32000) for x in buf]


def write_wav(tid, folder):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, '%s.wav' % tid)
    if os.path.exists(path) and os.path.getsize(path) > 100:
        return path
    data = synth(tid)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(struct.pack('<%dh' % len(data), *data))
    return path
