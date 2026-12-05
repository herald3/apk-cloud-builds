# یادآور دارو (Kivy، اندروید ۱۴ به بالا)

## ساخت APK
روی لینوکس (یا WSL):

    pip install buildozer cython
    cd kivy_app
    buildozer android debug          # خروجی: bin/*.apk

اجرا روی کامپیوتر برای تست: `pip install kivy arabic-reshaper python-bidi==0.4.2 plyer` و سپس `python main.py`

## فونت
پوشهٔ `fonts/` فقط DejaVuSans دارد (جایگزین). برای ظاهر بهتر `Vazirmatn-Regular.ttf` را در `fonts/` بگذارید؛ خودکار انتخاب می‌شود.

## افزودن بانک اطلاعاتی داروها
فایل `knowledge.py`: با کلیک روی نام دارو پنجره‌ای **خالی** باز می‌شود و تابع `fill_info(container, med, app)` صدا زده می‌شود.
هر ویجتی به `container` اضافه کنید. متن فارسی را با `FaLabel(ftext=...)` یا `FaParagraph(ftext=...)` بگذارید (نه `text`).
`find_interactions(meds)` لیست هشدار تداخل برمی‌گرداند (فعلاً خالی). `SHOW_TITLE=False` یعنی پنجرهٔ کاملاً خالی.

## محدودیت‌ها
- اعلان‌ها فقط وقتی برنامه باز یا در پس‌زمینه زنده است ارسال می‌شود (برای اعلان با برنامهٔ بسته سرویس بومی لازم است).
- در فیلد نام دارو، مکان‌نمای تایپ فارسی ممکن است کمی با متن نمایش‌داده‌شده هم‌خوان نباشد (محدودیت TextInput در Kivy).
- کد روی اندروید واقعی اجرا نشده؛ فقط منطق (`logic.py`, `jalali.py`) تست واحد دارد: `python -m unittest discover -s tests`
