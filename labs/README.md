# آزمایش‌های دوره

در ریشهٔ repo، `python -m labs.run --list` شناسهٔ تمرین‌ها را نشان می‌دهد. به عنوان نمونه، `python -m labs.run C03.01` دادهٔ همان درس را اجرا می‌کند. برای تغییر fixture از `--data` با یک JSON object کامل استفاده کن. پرسش، شرط قبولی، زمینه و راه‌حل مستقل در درس متناظر توصیف شده‌اند.

مدل‌های Python قطعی و مستقل از بازی‌اند. آن‌ها معادله، contract، خطای مرزی و سیاست طراحی را بررسی می‌کنند. `python scripts/test_native.py` اسکریپت واقعی مد را با AngelScript و TinyXML از SHA ثابت، روی میزبان fixture اجرا می‌کند. برای اندازه‌گیری رندر، collision و رفتار ورودی به [آزمون Windows](../reports/NATIVE-SMOKE.md) برو.

Blender از اسکریپت native خود برای دادهٔ شخصیت استفاده می‌کند. با این مسیر asset pipeline و آمار rigs بررسی می‌شوند. تبدیل skeleton و animation به فرمت اجرایی Phoenix یک آزمایش جداگانه است.
