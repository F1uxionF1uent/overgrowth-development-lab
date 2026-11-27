# شروع در ویندوز

Windows laptop · Python 3.10+ · Git · Overgrowth نصب‌شده با مجوز کاربر. برای کار آموزشی و static check تنها Git/Python لازم‌اند. ابزارهای اختیاری موجود را با Detect ببین و بستهٔ جدید را پیش از نصب مرور کن.

## ۱. مخزن، SHA موتور و اولین درس

```powershell
git clone https://github.com/F1uxionF1uent/overgrowth-development-lab.git
Set-Location -LiteralPath ".\overgrowth-development-lab"
.\scripts\Overgrowth-Lab.ps1 -Action Detect
.\scripts\Overgrowth-Lab.ps1 -Action Bootstrap
.\scripts\Overgrowth-Lab.ps1 -Action Bootstrap -Apply
py -3 -m labs.run C01.01
py -3 tools/validate.py
```

[درس C01.01](curriculum/modules/C01/C01.01.md) را با پیش‌بینی resolve یک فایل بخوان. اولین تغییر توسعه، افزودن یک نشانگر اصیلِ رنگ و شکل برای Gate B در شاخهٔ تازه است. ابتدا [قرارداد سطح](design/levels/white-rim.json) و [generator](scripts/generate_arena.py) را بخوان. یک case کوچک پیدا کردن نشانگر و مانع را جدا از تغییر art بنویس.

برای راه‌اندازی C++ native harness با compiler موجود `py -3 scripts/test_native.py` را اجرا کن. pin و SDK در پوشهٔ engine reference قرار می‌گیرند. برای build کامل engine در کپی جدا sparse checkout را غیرفعال کن تا تمام source و library tree حاضر شوند. CMake، Visual Studio و دادهٔ بازی پیش‌نیازهای جداگانه دارند. [راهنمای build رسمی در SHA ثابت](https://github.com/WolfireGames/overgrowth/blob/245fe4828631c84c0023d29d1525f5716ccb6106/COMPILING.md).

## ۲. مسیر پیش‌فرض بسته و آزمایش ایزوله

`Detect` پوشه‌های Steam و build ID قابل‌مشاهده را فهرست می‌کند. پیش‌فرض engine در Windows پوشهٔ Documents شناخته‌شده با زیرمسیر `Wolfire\Overgrowth` است. اگر build تو از `--write-dir` پشتیبانی می‌کند، مسیر جدا برای smoke مناسب است.

```powershell
$ArenaUserData = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "White Rim Test Data"
.\scripts\Overgrowth-Lab.ps1 -Action Deploy -UserData $ArenaUserData
.\scripts\Overgrowth-Lab.ps1 -Action Deploy -UserData $ArenaUserData -Apply
```

پارامتر `-GameInstall` اختیاری برای تثبیت مسیر نصب تجاری است. با `-Action Backup` و سپس `-Apply` نسخهٔ موجود به `ModBackups` در write root کپی می‌شود. اجرای مجدد همان payload hash را کنترل می‌کند. package موجود با محتوای متفاوت حفظ می‌شود. نصب دارای مجوز را ابتدا پیدا کن. برای write root استاندارد، کافی است `-UserData` را حذف کنی.

اگر مسیر اختصاصی انتخاب کردی، PowerShell را در فولدر نصب بازی باز کن و executable همان نصب را با `--write-dir "<مسیر مطلق write root>"` اجرا کن. اگر build پرچم را قبول نکرد، از مسیر Documents شناسایی‌شدهٔ خود بازی استفاده کن.

## ۳. اجرای اولیه

در منوی Mods بستهٔ White Rim را فعال و در صورت درخواست restart کن. از فهرست سطح‌های مد، **Floating Arena** را باز کن. buildهای متفاوت ممکن است compatibility notice نمایش دهند. نسخهٔ مشاهده‌شده را ثبت کن. در حالت Editor/fly موقعیت gateها را بررسی کن.

- F7 در مرکز شروع، سپس نزدیک A و سپس نزدیک B را تأیید می‌کند.
- رد شدن از شعاع ۱۴ یا پایین‌تر از y=-5 در حالت فعال شکست را ثبت می‌کند.
- F8 ماشین حالت را reset می‌کند. به مرکز برگرد و از نو شروع کن.
- F9 صدای کوتاه gate را خاموش/روشن می‌کند. متن مرحله باقی می‌ماند.
- F10 نمونه‌برداری Workbench را روشن یا خاموش می‌کند.

[شیت smoke و پیگیری لاگ](reports/NATIVE-SMOKE.md) · [فصل اول](curriculum/modules/C01/README.md) · [ادامه در Codex](workspace/CODEX-BOOTSTRAP.md).
