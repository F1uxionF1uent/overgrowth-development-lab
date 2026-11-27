# دیدارهای فنی و نمودارها

[فهرست ۳۲ صحنه و درس‌ها](manim/catalog.json) · [منبع Manim](manim/scenes.py) · [نقشهٔ engine](../engineering/architecture/PHOENIX.md) · [گراف دانش](../knowledge/README.md)

هر صحنه یک قرارداد یا مثال عددی را مستقل از rendering بازی آموزش می‌دهد. رنگ فیروزه‌ای دادهٔ جاری، کهربایی مقدار یا هدف، و قرمز حالت رد یا مرز است. نمودار casteljau، timing فریم و آزمون ray دارایی و دادهٔ ساخته‌شده در همین پروژه‌اند.

```powershell
manim -ql --media_dir visualizations/renders visualizations/manim/scenes.py DotProduct EulerComparison GateStateMachine
```

روی Work، syntax و هم‌خوانی نام کلاس‌ها و درس‌ها بررسی شده است. renderer Manim در محیط موجود نبود. راه‌اندازی Manim CE و وابستگی‌های rendering بعد از مرور کاربر انجام می‌شود. تصویر Blender شخصیت و نمودار نمونهٔ محاسباتی خروجی مستقل و با ابزار ثبت‌شده هستند.

[Blender preview](../assets/characters/Nila-preview.png) · [نمودار نمونهٔ fixture](diagrams/fixture-plates.png).
