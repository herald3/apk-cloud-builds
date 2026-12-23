"""دو زبانه: فارسی / English (بدون وابستگی به Kivy؛ قابل تست)."""
import datetime as dt

from jalali import to_jalali, weekday_index

LANG = 'fa'

_FA_DIG = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')

DAYS = {
    'fa': ['شنبه', 'یکشنبه', 'دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه'],
    'en': ['Saturday', 'Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'],
}
J_MONTHS = ['فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور',
            'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند']
G_MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
            'August', 'September', 'October', 'November', 'December']

# کلید: (فارسی, English). {0} {1} ... جای مقدارها.
STR = {
    'app_title': ('دفترچه دارو', 'Medication Notebook'),
    'tab': ('لـیـسـت داروهــا', 'Medication list'),
    'list_title': ('لیست داروها', 'Medication list'),
    'name_hint': ('نام دارو را بنویسید', 'Type the medicine name'),
    'add': ('+ افزودن', '+ Add'),
    'empty_list': ('هنوز دارویی اضافه نشده است. نام دارو را بنویسید و «افزودن» را بزنید.',
                   'No medicine added yet. Type a name and tap "Add".'),
    'alerts': ('اعلان', 'Alerts'),
    'alerts_on': ('اعلان: روشن', 'Alerts: on'),
    'alerts_off': ('اعلان: خاموش', 'Alerts: off'),
    'prev_week': ('هفته قبل', 'Prev week'),
    'next_week': ('هفته بعد', 'Next week'),
    'to': ('تا', 'to'),
    'row_day': ('روز', 'Day'),
    'tracker': ('جدول پیگیری مصرف', 'Intake tracker'),
    'no_meds_week': ('در این هفته دارویی در فهرست نیست.', 'No medicine is listed this week.'),
    'foot': ('* اطلاعات فقط روی همین دستگاه ذخیره می‌شود.',
             '* Data is stored only on this device.'),
    'lg_taken': ('مصرف شده', 'Taken'),
    'lg_open': ('مصرف نشده', 'Not taken'),
    'lg_late': ('از ساعت خود گذشته (امروز)', 'Past its time (today)'),
    'lg_off': ('بدون مصرف (یک روز یا بخشی از نوبت)', 'No intake (a day or part of a dose)'),
    'lg_stop': ('پایان دوره، توقف مصرف', 'Course ended, stop'),
    'hatch': ('هاشور', 'Hatch'),
    'solid': ('سیاه', 'Solid'),
    'stop_cell': ('توقف مصرف', 'Stop'),
    'dose_n': ('نوبت {0}', 'Dose {0}'),
    'unnamed': ('دارو', 'Medicine'),
    # فرم دارو
    'k_hourly': ('هر چند ساعت', 'Every few hours'),
    'k_daily': ('روزانه', 'Daily'),
    'k_alt': ('یک روز در میان', 'Every other day'),
    'k_weekly': ('هفتگی', 'Weekly'),
    'f_kind': ('نوع برنامه', 'Schedule type'),
    'f_every': ('فاصله بین نوبت‌ها', 'Interval between doses'),
    'every_h': ('هر {0} ساعت', 'Every {0} h'),
    'f_first': ('ساعت اولین نوبت (اختیاری)', 'First dose time (optional)'),
    'f_first_hint': ('اگر خالی بماند، ساعتی نمایش داده نمی‌شود و هشدار تأخیر هم نخواهید داشت.',
                     'If left empty, no times are shown and there is no late warning.'),
    'f_count': ('تعداد نوبت در روز و ساعت مصرف (اختیاری)', 'Doses per day and times (optional)'),
    'time': ('ساعت', 'Time'),
    'time_hint': ('۰۸:۰۰', '08:00'),
    'f_weekday': ('روز هفته', 'Day of week'),
    'f_amount': ('مقدار هر نوبت', 'Amount per dose'),
    'amount': ('مقدار مصرف :', 'Amount :'),
    'full': ('کامل', 'Full'),
    'half': ('یک دوم', 'Half'),
    'three': ('سه‌چهارم', '3/4'),
    'full_l': ('یک قرص', 'One tablet'),
    'half_l': ('نصف قرص', 'Half tablet'),
    'three_l': ('سه‌چهارم قرص', 'Three-quarter tablet'),
    'lbar': ('ماندن دارو در فهرست', 'Keep medicine in the list'),
    'l_always': ('همیشه', 'Always'),
    'l_week': ('هفته', 'Week'),
    'l_month': ('ماهانه', 'Month'),
    'l_manual': ('دستی', 'Manual'),
    'days_unit': ('روز', 'days'),
    'lh_manual_empty': ('تعداد روز را وارد کنید تا فعال شود.', 'Enter the number of days to activate.'),
    'lh_always': ('دارو تا وقتی حذفش نکنید در فهرست می‌ماند.',
                  'The medicine stays in the list until you delete it.'),
    'lh_month': ('{0} ماه ({1} روز) در فهرست می‌ماند و هر هفته خودکار در جدول می‌آید. تا {2}.',
                 '{0} month(s) ({1} days) in the list; it appears in the table every week automatically. Until {2}.'),
    'lh_week': ('{0} هفته در فهرست می‌ماند؛ تا {1}.', '{0} week(s) in the list; until {1}.'),
    'lh_manual': ('{0} روز در فهرست می‌ماند؛ تا {1}، بعد کنار می‌رود.',
                  '{0} days in the list; until {1}, then it is removed.'),
    'save': ('ثبت', 'Save'),
    'del_q': ('«{0}» و همهٔ سابقهٔ مصرفش حذف شود؟', 'Delete "{0}" and all its intake history?'),
    'del_yes': ('بله، حذف شود', 'Yes, delete'),
    'cancel': ('انصراف', 'Cancel'),
    'renew': ('تمدید فهرست', 'Renew list'),
    'show_old': ('نمایش داروهای تمام‌شده ({0})', 'Show finished medicines ({0})'),
    'hide_old': ('پنهان کردن داروهای تمام‌شده ({0})', 'Hide finished medicines ({0})'),
    'sum_hourly': ('هر {0} ساعت', 'Every {0} h'),
    'sum_weekly': ('هفتگی، {0}', 'Weekly, {0}'),
    'sum_list': ('فهرست {0}', 'List: {0}'),
    'n_week': ('{0} هفته', '{0} wk'),
    'n_month': ('{0} ماه', '{0} mo'),
    'n_days': ('{0} روز', '{0} d'),
    # خلاصهٔ امروز
    'next_dose': ('نوبت بعدی: {0}ساعت {1} ({2})', 'Next dose: {0}at {1} ({2})'),
    'late_n': ('{0} نوبت از ساعت خود گذشته و ثبت نشده', '{0} dose(s) past due and not logged'),
    # اطلاعات دارو
    'close': ('بستن', 'Close'),
    # اعلان
    'ask_title': ('می‌خواهید یادآوری مصرف دارو داشته باشید؟', 'Do you want medication reminders?'),
    'ask_set': ('تنظیم اعلان', 'Set up alerts'),
    'ask_no': ('الان نه', 'Not now'),
    'n_title': ('تنظیم اعلان‌ها', 'Alert settings'),
    'n_power': ('اعلان مصرف دارو', 'Medication alerts'),
    'n_is_on': ('روشن است', 'On'),
    'n_is_off': ('خاموش است', 'Off'),
    'n_type': ('نوع اعلان (می‌توانید هر دو را فعال کنید)', 'Alert type (you can enable both)'),
    'n_msg': ('پیام', 'Message'),
    'n_msg_s': ('اعلان روی صفحه', 'On-screen notice'),
    'n_snd': ('آلارم', 'Alarm'),
    'n_snd_s': ('صدا و ویبره', 'Sound and vibration'),
    'n_sound': ('صدای اعلان', 'Alert sound'),
    'n_sound_hint': ('برای شنیدن صدا ▶ را بزنید و برای انتخاب روی نام صدا بزنید.',
                     'Tap the play icon to preview; tap the name to choose.'),
    'n_size': ('اندازهٔ پیام روی صفحه', 'On-screen message size'),
    'n_small': ('کوچک', 'Small'),
    'n_small_s': ('یک کارت جمع‌وجور', 'A compact card'),
    'n_wide': ('افقی بزرگ', 'Wide'),
    'n_wide_s': ('به عرض صفحه', 'Full width'),
    'n_off_hint': ('با روشن کردن اعلان، نوع پیام، صدا و اندازهٔ آن را انتخاب می‌کنید.',
                   'Turn alerts on to choose the message type, sound and size.'),
    'n_done': ('تمام', 'Done'),
    'tone_short': ('کوتاه', 'Short'),
    'tone_short_d': ('یک بوق کوتاه، در حد اعلان معمولی', 'One short beep, like a normal notification'),
    'tone_double': ('دو بوق', 'Double beep'),
    'tone_double_d': ('دو نت کوتاه پشت هم', 'Two short notes'),
    'tone_bell': ('زنگوله ملایم', 'Soft bell'),
    'tone_bell_d': ('سه نت آرام و بلندتر از اعلان', 'Three gentle notes, longer than a notice'),
    'tone_alarm': ('آلارم متوسط', 'Medium alarm'),
    'tone_alarm_d': ('چند بوق تند، حدود ۲ ثانیه', 'Several quick beeps, about 2 s'),
    'tone_long': ('آلارم بلند و طولانی', 'Long loud alarm'),
    'tone_long_d': ('حدود ۶ ثانیه؛ برای وقتی که نباید جا بماند', 'About 6 s, for doses you must not miss'),
    'note_title': ('وقت مصرف دارو', 'Time for your medicine'),
    'note_swipe': ('بعد از مصرف، یادآوری را به راست بکشید.', 'After taking it, swipe the reminder right.'),
    'note_more': ('و {0} یادآوری دیگر · ', 'and {0} more · '),
    'ack_btn': ('متوجه شدم', 'Got it'),
    'alert_title': ('هشدار تداخل دارویی', 'Drug interaction warning'),
    'wiki_loading': ('در حال دریافت از ویکی‌پدیا…', 'Loading from Wikipedia…'),
    'wiki_err': ('دریافت اطلاعات انجام نشد. اینترنت را بررسی کنید و دوباره تلاش کنید.',
                 'Could not load the information. Check your internet connection and try again.'),
    'wiki_none': ('در ویکی‌پدیا مقاله‌ای برای این نام پیدا نشد. نام را با املای دیگر (مثلاً نام ژنریک دارو) امتحان کنید.',
                  'No Wikipedia article was found for this name. Try another spelling (e.g. the generic drug name).'),
    'wiki_retry': ('تلاش دوباره', 'Try again'),
    'wiki_other': ('نتایج دیگر:', 'Other results:'),
    'wiki_cached': ('(نسخهٔ ذخیره‌شده روی دستگاه)', '(saved copy on this device)'),
    'wiki_src': ('منبع: ویکی‌پدیا ({0}) · {1} · مجوز CC BY-SA 4.0',
                 'Source: Wikipedia ({0}) · {1} · licensed CC BY-SA 4.0'),
    'wiki_disc': ('این متن عمومی و آموزشی است و جایگزین نظر پزشک یا داروساز نیست.',
                  'This text is general information and does not replace advice from your doctor or pharmacist.'),
    'g_about': ('دربارهٔ دارو', 'About this medicine'),
    'g_uses': ('فواید و موارد مصرف', 'Benefits and uses'),
    'g_effects': ('عوارض جانبی', 'Side effects'),
    'g_warnings': ('هشدارها و تداخل‌ها', 'Warnings and interactions'),
    'g_other': ('اطلاعات بیشتر', 'More information'),
    'g_types': ('انواع و دوزها (مدل‌های موجود)', 'Types and strengths (available models)'),
    'types_none': ('برای مدل و دوز دقیق داروی خودتان، جعبه یا برگهٔ راهنمای دارو را بخوانید و دوز را از پزشک بپرسید.',
                   'For the exact model and strength you take, read the box or the patient leaflet and ask your doctor about the dose.'),
    'lang_fa': ('فارسی', 'فارسی'),
    'lang_en': ('English', 'English'),
}


def set_lang(l):
    global LANG
    LANG = 'en' if l == 'en' else 'fa'


def is_fa():
    return LANG == 'fa'


def t(key, *args):
    fa, en = STR[key]
    s = fa if LANG == 'fa' else en
    return s.format(*args) if args else s


def num(n):
    s = str(n)
    return s.translate(_FA_DIG) if LANG == 'fa' else s


def day_name(i):
    return DAYS[LANG][i]


def fmt_dm(d):
    if LANG == 'fa':
        _, m, day = to_jalali(d)
        return '%s %s' % (num(day), J_MONTHS[m - 1])
    return '%s %d' % (G_MONTHS[d.month - 1], d.day)


def fmt_full(d):
    if LANG == 'fa':
        y, m, day = to_jalali(d)
        return '%s %s %s %s' % (day_name(weekday_index(d)), num(day), J_MONTHS[m - 1], num(y))
    return '%s, %s %d, %d' % (day_name(weekday_index(d)), G_MONTHS[d.month - 1], d.day, d.year)


def fmt_time(hhmm):
    """۱۴:۰۵ -> «۰۲:۰۵ ب.ظ» / «02:05 PM»"""
    h, m = int(hhmm[:2]), hhmm[3:5]
    ap = ('ق.ظ' if h < 12 else 'ب.ظ') if LANG == 'fa' else ('AM' if h < 12 else 'PM')
    return '%s %s' % (num('%02d:%s' % ((h % 12) or 12, m)), ap)


def all_keys_used_ok():
    return all(isinstance(v, tuple) and len(v) == 2 for v in STR.values())
