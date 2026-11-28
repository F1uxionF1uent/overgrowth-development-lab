---
title: "راه‌حل‌های کامل تمرین‌های فصل ۰"
chapter: "M00"
tags: [solutions, m00]
---

# راه‌حل‌های کامل تمرین‌های فصل ۰

## تمرین M00.01 (Task Manager و شناخت سخت‌افزار)
- با فشردن `Ctrl + Shift + Esc` و باز کردن تب **Performance**:
  - بخش **CPU** مدل پردازنده و تعداد هسته‌ها را نشان می‌دهد.
  - بخش **Memory** حجم کل RAM (مثلاً ۱۶ یا ۳۲ گیگابایت) و میزان مصرف فعلی را نشان می‌دهد.
  - بخش **GPU** مدل کارت گرافیک (مثلاً NVIDIA GTX 1650) را نشان می‌دهد.

## تمرین M00.02 (کار با PowerShell)
خروجی سالم پس از اجرای `mkdir first-practice` و `cd first-practice` و `pwd`:
```text
Path
----
C:\Users\Admin\Desktop\first-practice
```
و دستور `ls` هیچ فایلی برنمی‌گرداند چون پوشه تازه ساخته شده است.

## تمرین M00.03 (بررسی وضعیت Git)
خروجی سالم `git status` داخل پوشه مخزن:
```text
On branch phase2/portal
Your branch is up to date with 'origin/phase2/portal'.
nothing to commit, working tree clean
```

## تمرین M00.04 (اولین تغییر در `arena.as`)
در هر تغییر متنی داخل `arena.as`:
1. هیچ علامت `;` یا `"` را در انتهای خط پاک نکنید.
2. بعد از ذخیره (`Ctrl + S`) دایره سفید کنار نام فایل در VS Code باید ناپدید شود.
3. برای اطمینان از خراب نشدن ساختار XML و کدها، در پوشه مخزن اسکریپت اعتبارسنجی پایتون (`python tools/validate.py`) را اجرا کنید.
