# Open Cooler Monitor
برنامهٔ متن‌باز و غیررسمی برای نمایشگر USB با شناسهٔ 5131:2007. وابسته به Redragon نیست.

## اجرا
1. `pip install -r requirements.txt`
2. فایل `LibreHardwareMonitorLib.dll` (و وابستگی‌هایش) را کنار کدها بگذارید.
3. با دسترسی Administrator: `python app.py`

نسخهٔ exe را GitHub Actions می‌سازد (تب Actions، بخش Artifacts).
برنامهٔ اصلی را قبل از اجرا ببندید.

## هنوز روی دستگاه واقعی تست نشده
معنی `show_mode` و بایت‌های `aux` باید با آزمایش تأیید شود.

## اجرای پس‌زمینه
دکمهٔ Enable autostart برنامه را هنگام ورود به ویندوز کنار ساعت اجرا می‌کند. دکمهٔ ✕ فقط پنجره را پنهان می‌کند؛ خروج از منوی آیکن است.
