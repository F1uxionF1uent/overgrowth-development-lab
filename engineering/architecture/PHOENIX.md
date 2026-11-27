# معماری Phoenix در pin پروژه

مرجع به `245fe4828631c84c0023d29d1525f5716ccb6106`، شاخهٔ عمومی `main` و تاریخ commit **2025-03-20** متصل است. رکورد [anchorها](../source-analysis/anchors.json) برای هر اشاره، path، خط، symbol و لینک immutable دارد. وضعیت [قابلیت‌ها](../api-catalog/EXTENSIONS.md) و [پوشش scan](../source-analysis/coverage.json) جدا ثبت شده‌اند.

## ایجاد، tick و پایان

```mermaid
flowchart TD
    A["GameMain"] --> B["Engine Initialize"]
    B --> C["SDL, Input, Assets, Mods"]
    B --> D["Sound and Graphics"]
    C --> E["Outer frame"]
    D --> E
    E -->|unpaused| F["SceneGraph tick"]
    E -->|paused| G["UI clock and editor camera"]
    F --> H["Level callbacks"]
    G --> H
    H --> I["Gated Engine Draw"]
    I -->|next frame| E
    E -->|quit| J["Engine Dispose"]
```

- `OG-BOOT`، `OG-INIT` و `OG-DISPOSE` سه نقطهٔ lifecycle‌اند. initialize شامل asset manager، ورودی، mod discovery، صدا و renderer است.
- `OG-PLAY-TICK` ورودی، فیزیک/صحنه و level را در شاخهٔ فعال نشان می‌دهد. `OG-PAUSED-TICK` از ساعت UI و camera editor استفاده می‌کند و callback سطح را هم با مقدار pause می‌خواند.
- SceneGraph مخزن entity و پیمایش draw است. objectهای گذرا را با ID و resolve همان نمونه inspect کن. index شخصیت و ID entity برای هدف‌های متفاوت‌اند.
- draw بسته به شرایط loop frame و mode است. postprocess، depth و scene passها هدف‌های جدا دارند. `OG-DRAW` و `OG-SCENE-DRAW` ابتدا برای tracing استفاده شوند.

## بارگذاری سطح و script context

```mermaid
sequenceDiagram
    participant E as Engine
    participant L as LevelLoader
    participant S as SceneGraph
    participant A as Level contexts
    E->>L: Load level data
    L->>S: Parse XML and add entities
    L->>S: Configure sky, camera and navmesh
    E->>A: Initialize level
    A->>A: Core, level-specific, active mod hooks
    A->>A: Attach bindings and call Init
    loop Simulation or paused UI step
      E->>A: Update with pause flag
    end
```

`OG-LOAD` مسیر orchestration را ثبت می‌کند. `OG-LEVEL-DATA` از `ParseLevelXML`، سازندهٔ entity و sky/camera/navmesh استفاده می‌کند. مستند تاریخی Level Format گاهی با serializer تک‌ریشه متفاوت است. `OG-LEVEL-XML` خواندن هر دو شکل را نشان می‌دهد.

در `OG-HOOK`، core `level.as`، script سطح و `LevelHookFile`های فعال هرکدام ASContext مستقل دارند. arena با script سطح و scope خودش در engine می‌آید. `OG-LEVEL-UPDATE` امضای فعلی و fallback legacy، `OG-MESSAGE` dispatch و `OG-LEVEL-DRAW` گذرهای GUI را نشان می‌دهند. MovementObject context و update period مجزا دارد.

## فیزیک، انیمیشن و قابلیت توسعه

| موضوع | مسیر قابل پیگیری | آزمون بعدی |
| --- | --- | --- |
| Input و Camera | `OG-POLL` → `OG-AS-INPUT` و `OG-CTRL` · `OG-CAM-OBJ` برای دوربین editor | edge واقعی و focus در حالت‌های مختلف |
| Collision و navmesh | `OG-PHYSICS` · `OG-ENV` · `OG-NAV` | تماس روی cap و مرز خطر، سپس خروجی mesh |
| Combat و animation | `OG-AS-CHAR` · `OG-COMBAT` · `OG-ATTACK-XML` · `OG-ANIM-LOAD` | actor اصیل با rig تبدیل‌شده و marker |
| Asset lifetime | `OG-ASSET-SYNC` · `OG-ASSET` · `OG-ENV-LOAD` | invalid reference، cache و warmup |
| Rendering و صدا | `OG-DRAW` · `OG-SCENE-DRAW` · `OG-AUDIO` | frame capture و A/B هزینهٔ overlay |
| Campaign | `OG-CAMPAIGN` · `OG-MOD-LEVEL` · `OG-MESSAGE` | save/reload هر پایان با binary مشخص |

## Build و خط مرزی

CMake entry زیر `Projects/CMakeLists.txt` است. `AUX_DATA` به نصب دارای مجوز اشاره می‌کند. scriptهای ویندوز و لینوکس زیر `Tools/` و build/analyze/format/Steam زیر `.github/workflows/` بالادست ثبت شده‌اند. `Auxiliary` و `Proprietary` gitlinkهای مخصوص مخازن Wolfire هستند. upstream دستور می‌دهد کاربران عمومی آن‌ها را راه‌اندازی نکنند.

harness به SDK 2.32.0 و TinyXML پین‌شده build می‌کند و callback واقعی اجرا می‌شود. استفاده از fixture به معنای عبور بارگذاری مدل، shader، ورودی، audio یا runtime engine نیست. `aslevel_docs.h` و `aschar_docs.h` در نقاط `OG-AS-LEVEL-DOC` و `OG-AS-CHAR-DOC` به write root صادر می‌شوند. بازی نصب‌شده برای تولید و مقایسهٔ واقعی آن‌ها لازم است.
