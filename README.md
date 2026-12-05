# میو پلنر (Mio Planner) — نسخه‌ی Kivy برای اندروید ۱۴ به بالا

## ساخت APK (روی اوبونتو یا WSL)
```bash
sudo apt update && sudo apt install -y git zip unzip openjdk-17-jdk python3-pip autoconf libtool pkg-config \
     zlib1g-dev libncurses5-dev libncursesw5-dev libtinfo5 cmake libffi-dev libssl-dev
pip install --user buildozer cython==0.29.36
cd mio_kivy
buildozer android debug        # اولین بار حدود ۳۰ تا ۶۰ دقیقه طول می‌کشد
# خروجی: bin/mioplanner-1.0.0-arm64-v8a-debug.apk
adb install -r bin/*.apk
```

## فونت
برنامه با فونت DejaVu Sans (داخل `assets/fonts`) کار می‌کند و همه‌ی حروف فارسی را دارد.
برای ظاهر زیباتر، فایل‌های `Vazirmatn-Regular.ttf` و `Vazirmatn-Bold.ttf` را در همان پوشه بگذار؛ خودکار انتخاب می‌شوند.

## اجرا روی کامپیوتر برای تست
```bash
pip install kivy arabic-reshaper python-bidi==0.4.2
python main.py
python -m unittest discover tests
```

## ساختار
- `main.py` — رابط کاربری Kivy (تقویم، اهداف، مالی، تنظیمات)
- `core.py` — منطق بدون Kivy: تقویم شمسی، ذخیره‌سازی JSON، رنگ نوار هدف
- `icon_rules.py` — قوانین تشخیص خودکار آیکون از متن برنامه
- `assets/icons` — آیکون‌های PNG سفید که در برنامه رنگ می‌گیرند

## تقویم و صفحه‌ی لودینگ
- روزهای ماه مربعی‌اند. با یک ضربه روی روز، همان روز انتخاب می‌شود و کارهایش زیر تقویم نمایش داده می‌شود (تیک‌زدن کار همان‌جا انجام می‌شود). ضربه‌ی دوباره روی روز انتخاب‌شده، یا دکمه‌ی «+»، پنجره‌ی ویرایش را باز می‌کند.
- صفحه‌ی لودینگ (`PawLoader` در `main.py`): رد پاها یکی‌یکی به سمت بالا می‌روند و فقط ۴ قدم آخر روی صفحه می‌ماند؛ قدم‌های قبلی محو می‌شوند.
- فایل‌های آیکون و لودینگ در `assets/brand` هستند (`icon.png`، `presplash.png`، `paw_l.png`، `paw_r.png`).
