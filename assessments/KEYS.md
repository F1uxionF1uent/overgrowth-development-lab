# کلید پیش‌آزمون و آزمون عملی

- **A1**. مسیر manifest `f1ux-arena/floating_arena.xml` تحت `Data/Levels` است. `type_file` به Object XML می‌رود، سپس `Model` و mapها. مرجع `OG-MOD-LEVEL` و `OG-OBJECT`.
- **A2**. dot=۳، cos=۰٫۶، زیر cos(۴۵°)≈۰٫۷۰۷ و بیرون مخروط.
- **A3**. tick ۶ اولین recovery است، چون active بازهٔ [۴،۶) دارد.
- **A4**. در حالت در حال اجرا outside اولویت می‌گیرد و Lost می‌دهد. Reset لازم است.
- **A5**. harness همان bytecode قابل کامپایل با میزبان mock را dispatch می‌کند. در Windows، خود موتور ورودی، رندر، مدل و dataهای وابسته را فراهم می‌کند.

## نتایج مرجع آزمون عملی

| آزمون | معیار کنترل |
| --- | --- |
| P1 | `C01.08` باید `a,lost,ready,a,b,won` بدهد. ReadCharacter index و ReadCharacterID دو قرارداد جدا. یک gate wrong-order تست شود. |
| P2 | segment از ۰ تا −۶ با مانع در −۳ و clearance نصف، انتهای camera برابر −۲٫۵. تعداد frame در ۳۰/۶۰ متفاوت است و endpoint smoothing در زمان مساوی ثابت می‌ماند. |
| P3 | hit فعال به ID یکتا. guard و step فایل Blender با مجموع وزن ۱. شکل artifact به‌تنهایی native rig را ثابت نمی‌کند. |
| P4 | مسیر cost=۶ در vertical slice، پوشیدگی true برای مانع و replace صف به follow-route. نتیجهٔ blocked باید تست مستقل داشته باشد. |
| P5 | در هر replay دقیقاً یکی از keepers-ending یا guild-ending باید باشد. transmittance نیمه در فاصلهٔ ۱۰ در fixture مه. |
| P6 | اجرای local CI، مقایسهٔ SHA256 ZIP، مرور cue در mute و motion کم. rowهای Windows و p95 را با مشاهده یا مقدار pending ثبت کن. |
