#!/usr/bin/env python3
"""
Enhanced Astro Starlight Content Sync & Beginner/Media Enrichment Engine
- Syncs all canonical repository Markdown files into portal-astro/src/content/docs/
- Generates the Zero-to-Hero Absolute Beginner Track (zero-to-hero/) with visual SVG guides,
  embedded YouTube videos, curated free books/courses, <Steps>, and interactive self-checks.
- Enriches EVERY lesson page (C01-C12 and U01-U24) automatically with:
  1) Plain-language Persian study guide banner
  2) Interactive local-storage 4-step lesson progress checklist
  3) Auto-matched Books, Courses, Videos (with YouTube embeds!), and Web Docs from research/combined-catalog.jsonl
"""
from __future__ import annotations
import argparse, html, json, os, re, shutil
from collections import defaultdict
from pathlib import Path

SKIP_DIRS = {
    ".git", ".github", ".obsidian", "node_modules", "__pycache__",
    "dist", "_site", "site", "upstream", "portal-astro", "wikijs"
}

def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if ln.strip():
            try:
                out.append(json.loads(ln))
            except Exception:
                pass
    return out

def extract_youtube_id(url: str) -> str | None:
    if not url:
        return None
    m = re.search(r"(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/)([A-Za-z0-9_-]{11})", url)
    return m.group(1) if m else None

def parse_fm_and_body(text: str) -> tuple[dict[str, str], str]:
    meta: dict[str, str] = {}
    if text.startswith("---\n") or text.startswith("---\r\n"):
        lines = text.splitlines()
        for i in range(1, min(len(lines), 80)):
            if lines[i].strip() == "---":
                for ln in lines[1:i]:
                    if ":" in ln:
                        k, v = ln.split(":", 1)
                        meta[k.strip().lower()] = v.strip().strip('"').strip("'")
                return meta, "\n".join(lines[i + 1 :]).lstrip("\n")
    return meta, text

def yaml_escape(val: str) -> str:
    clean = re.sub(r"[\r\n]+", " ", val).strip()
    clean = clean.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{clean}"'

def section_slug(rel: str) -> str:
    parts = rel.split("/")
    if len(parts) == 1:
        return f"start/{rel}"
    if parts[0] == "curriculum":
        if len(parts) > 2 and parts[1] in {"universal", "competencies", "learning-paths", "mappings", "specializations"}:
            return f"universal/{'/'.join(parts[1:])}"
        return f"applied/{'/'.join(parts[1:])}"
    return rel

def convert_wikilinks(body: str) -> str:
    def _wl(m: re.Match[str]) -> str:
        inner = m.group(1)
        label = inner.split("|", 1)[1] if "|" in inner else inner.split("/")[-1]
        return f"**{label.strip()}**"
    return re.sub(r"\[\[([^\]]+)\]\]", _wl, body)

def build_resource_index(root: Path) -> tuple[dict[str, list[dict]], dict[str, list[dict]]]:
    rows = load_jsonl(root / "research" / "combined-catalog.jsonl")
    if not rows:
        rows = load_jsonl(root / "research" / "source-catalog.jsonl")
    by_lesson: dict[str, list[dict]] = defaultdict(list)
    by_module: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        lids = r.get("lesson_ids") or []
        mids = r.get("module_ids") or []
        if isinstance(lids, str):
            lids = [x.strip() for x in re.split(r"[,;|]", lids) if x.strip()]
        if isinstance(mids, str):
            mids = [x.strip() for x in re.split(r"[,;|]", mids) if x.strip()]
        for lid in lids:
            by_lesson[lid.upper()].append(r)
        for mid in mids:
            by_module[mid.upper()].append(r)
    return by_lesson, by_module

def detect_lesson_and_module(rel: str) -> tuple[str | None, str | None]:
    m_les = re.search(r"\b([CU]\d{2}\.\d{2})\b", rel, re.I)
    m_mod = re.search(r"\b([CU]\d{2})\b", rel, re.I)
    return (m_les.group(1).upper() if m_les else None, m_mod.group(1).upper() if m_mod else None)

def build_enrichment_markdown(rel: str, title: str, lesson_id: str | None, module_id: str | None, resources: list[dict]) -> tuple[str, str]:
    # Top beginner guide + interactive checklist
    stage_label = lesson_id or module_id or "مستند فنی"
    safe_id = re.sub(r"[^a-zA-Z0-9_-]", "_", rel)
    top_block = f"""
:::tip[راهنمای مطالعه ساده این مرحله ({stage_label})]
اگر تازه وارد دنیای کامپیوتر و برنامه‌نویسی شده‌اید، هیچ عجله‌ای نکنید: ابتدا **تعریف ساده** و **مثال‌ها** را بخوانید، سپس ویدیوها و منابع پایین صفحه را ببینید و در پایان تمرین را امتحان کنید. هر زمان به اصطلاح ناآشنایی برخوردید، از [مسیر شروع از صفرِ صفر](/overgrowth-development-lab/zero-to-hero/00-computer-from-zero/) کمک بگیرید.
:::

<div class="odl-checklist" data-lesson-key="{safe_id}">
  <div class="odl-checklist-title">چک‌لیست پیشرفت شما در این صفحه (ذخیره خودکار در مرورگر)</div>
  <label><input type="checkbox" data-step="read" /> ۱. متن اصلی و مثال‌های این مرحله را خواندم</label>
  <label><input type="checkbox" data-step="media" /> ۲. ویدیو یا منبع تکمیلی پایین صفحه را دیدم</label>
  <label><input type="checkbox" data-step="practice" /> ۳. تمرین یا کد این بخش را روی سیستم خودم امتحان کردم</label>
  <label><input type="checkbox" data-step="review" /> ۴. می‌توانم مفهوم اصلی این صفحه را به زبان ساده توضیح دهم</label>
</div>

"""

    # Categorize matched resources
    videos, books, courses, web_docs = [], [], [], []
    seen = set()
    for r in resources:
        url = (r.get("access_url") or r.get("canonical_url") or r.get("url") or "").strip()
        rtitle = (r.get("title") or "").strip()
        if not rtitle or (rtitle, url) in seen:
            continue
        seen.add((rtitle, url))
        rtype = str(r.get("resource_type") or r.get("type") or "").lower()
        if "video" in rtype or "youtube" in url.lower() or "lecture" in rtype:
            videos.append(r)
        elif "book" in rtype:
            books.append(r)
        elif "course" in rtype:
            courses.append(r)
        else:
            web_docs.append(r)

    bottom_parts = ["\n---\n", "## جعبه منابع چندرسانه‌ای و مطالعه عمیق این مرحله\n"]
    if not (videos or books or courses or web_docs):
        bottom_parts.append(
            "برای مطالعه منابع مکمل این بخش می‌توانید از [دوره رایگان Harvard CS50](https://pll.harvard.edu/course/cs50-introduction-computer-science)، "
            "[کتاب آنلاین رایگان Nature of Code](https://natureofcode.com/) و [دوره ریاضیات بازی Freya Holmér](https://www.youtube.com/watch?v=fjOdtSu4Lm4) استفاده کنید.\n"
        )
    else:
        if videos:
            bottom_parts.append("### ویدیوها و سخنرانی‌های آموزشی\n")
            embedded = 0
            for v in videos[:4]:
                u = (v.get("access_url") or v.get("canonical_url") or v.get("url") or "").strip()
                t = html.escape(str(v.get("title", "")))
                au = html.escape(str(v.get("authors") or v.get("author") or ""))
                yt = extract_youtube_id(u)
                if yt and embedded < 2:
                    embedded += 1
                    bottom_parts.append(
                        f'<div class="odl-video-card"><div class="odl-video-meta"><strong>{t}</strong>'
                        f'{f" — {au}" if au else ""}</div>'
                        f'<div class="odl-video-frame"><iframe src="https://www.youtube-nocookie.com/embed/{yt}" '
                        f'title="{t}" loading="lazy" allowfullscreen></iframe></div></div>\n'
                    )
                elif u:
                    au_str = f" — {v.get('authors')}" if v.get("authors") else ""; bottom_parts.append(f"- **[{v.get('title')}]({u})**{au_str}\n")

        if books:
            bottom_parts.append("\n### کتاب‌های مرجع پیشنهادی\n")
            for b in books[:5]:
                u = (b.get("access_url") or b.get("canonical_url") or b.get("purchase_url") or "").strip()
                yr = f" ({b.get('publication_year')})" if b.get("publication_year") else ""
                au = f" — {b.get('authors')}" if b.get("authors") else ""
                link = f"[{b.get('title')}]({u})" if u else str(b.get("title"))
                bottom_parts.append(f"- **{link}**{au}{yr}\n")

        if courses:
            bottom_parts.append("\n### دوره‌های آنلاین و دانشگاهی\n")
            for c in courses[:4]:
                u = (c.get("access_url") or c.get("canonical_url") or "").strip()
                au = f" — {c.get('authors')}" if c.get("authors") else ""
                link = f"[{c.get('title')}]({u})" if u else str(c.get("title"))
                bottom_parts.append(f"- **{link}**{au}\n")

        if web_docs:
            bottom_parts.append("\n### مقالات، مستندات وب و مخازن کد\n")
            for w in web_docs[:6]:
                u = (w.get("access_url") or w.get("canonical_url") or "").strip()
                link = f"[{w.get('title')}]({u})" if u else str(w.get("title"))
                bottom_parts.append(f"- {link}\n")

    bottom_parts.append(
        "\n<details class=\"odl-selfcheck\">\n"
        "<summary>خودارزیابی سریع قبل از رفتن به مرحله بعد (کلیک کنید)</summary>\n\n"
        "۱. آیا می‌توانید هدف اصلی این مرحله را در دو جمله ساده بدون اصطلاحات پیچیده توضیح دهید؟\n"
        "۲. اگر در اجرای مثال یا کد این بخش با خطا روبه‌رو شدید، دقیقاً کدام فایل یا خط را باید بررسی کنید؟\n"
        "۳. تیک‌های چک‌لیست بالای صفحه را بزنید تا پیشرفت شما در مرورگرتان ثبت شود.\n"
        "</details>\n"
    )
    return top_block, "\n".join(bottom_parts)

def write_zero_to_hero_track(out: Path) -> None:
    zdir = out / "zero-to-hero"
    zdir.mkdir(parents=True, exist_ok=True)

    page0 = """---
title: "گام ۰: کامپیوتر از صفرِ صفر (بدون هیچ پیش‌زمینه‌ای)"
description: "آشنایی بسیار ساده و تصویری با فایل، پوشه، حافظه، پردازنده و منطق کار کامپیوتر برای تازه‌کارهای مطلق."
sidebar:
  order: 1
---

import { Steps, Aside } from '@astrojs/starlight/components';

<Aside type="tip" title="خیالتان راحت باشد!">
این صفحه دقیقاً برای کسی نوشته شده که تا امروز هیچ تجربه‌ای در برنامه‌نویسی، کار با ترمینال یا بازی‌سازی نداشته است. هیچ پیش‌فرضی نداریم و همه‌چیز را با مثال‌های روزمره توضیح می‌دهیم.
</Aside>

## کامپیوتر اصلاً چطور کار می‌کند؟

به جای اینکه کامپیوتر را یک جعبه مرموز و پیچیده ببینید، آن را مثل یک **دفتر کار معمولی** تصور کنید:

<figure class="odl-figure">
  <img src="/overgrowth-development-lab/assets/diagrams/computer-basics-map.svg" alt="نمودار ساده نحوه کار کامپیوتر با تشبیه به دفتر کار" />
  <figcaption>تصویر ۱: ارتباط میان دیسک (قفسه کتابخانه)، RAM (میز کار)، پردازنده (مغز و نقاش) و صفحه نمایش.</figcaption>
</figure>

### ۴ مفهوم کلیدی که در ۳ دقیقه یاد می‌گیرید

1. **فایل (File):** مثل یک برگه کاغذ یا دفترچه است. هر فایل یک اسم و یک **پسوند** (سه یا چهار حرف بعد از نقطه) دارد که نوع آن را مشخص می‌کند؛ مثلاً `.txt` یعنی متن ساده، `.png` یعنی عکس و `.py` یعنی دستورالعمل به زبان پایتون.
2. **پوشه (Folder / Directory):** مثل زونکن یا کشو است که فایل‌های مرتبط را داخلش می‌گذاریم تا گم نشوند.
3. **ترمینال (Terminal / PowerShell):** به جای اینکه با موس روی دکمه‌ها کلیک کنید، می‌توانید با تایپ یک جمله کوتاه به کامپیوتر بگویید چه کاری انجام دهد.
4. **مخزن (Repository / Git):** مثل یک «ماشین زمان» برای پوشه پروژه شماست که تمام تغییرات فایل‌ها را ذخیره می‌کند تا هیچ‌وقت زحماتتان پاک نشود.

## ویدیوی پیشنهادی (تماشا مستقیم همین‌جا)

<div class="odl-video-card">
  <div class="odl-video-meta"><strong>Early Computing — Crash Course Computer Science #1</strong> (آشنایی تصویری و جذاب با منطق کامپیوتر)</div>
  <div class="odl-video-frame">
    <iframe src="https://www.youtube-nocookie.com/embed/O5nskjZ_GoI" title="Crash Course Computer Science #1" loading="lazy" allowfullscreen></iframe>
  </div>
</div>

## کتاب، دوره و منابع رایگان این گام
- **دوره دانشگاهی رایگان:** [Harvard CS50: Introduction to Computer Science](https://pll.harvard.edu/course/cs50-introduction-computer-science) — بهترین دوره جهان برای کسانی که هیچ پیش‌زمینه‌ای در علوم کامپیوتر ندارند (دو سوم دانشجویان آن اولین بار است که کد می‌نویسند).
- **کتاب آنلاین رایگان:** [The Nature of Code نوشته Daniel Shiffman](https://natureofcode.com/) — توضیح بسیار روان از حرکت، نیروها و شبیه‌سازی در دنیای دیجیتال.

## تمرین ۲ دقیقه‌ای بدون کدنویسی
<Steps>
1. روی صفحه دسکتاپ ویندوز خود کلیک راست کنید و یک پوشه جدید به نام `my-first-lab` بسازید.
2. داخل آن پوشه کلیک راست کنید و یک فایل متنی جدید (`Text Document`) بسازید و داخلش بنویسید: `سلام دنیای بازی‌سازی!`.
3. فایل را با کلیدهای `Ctrl + S` ذخیره کنید و ببندید. تبریک! شما اولین فایل پروژه خود را ساختید.
</Steps>

<details class="odl-selfcheck">
<summary>آزمونک خودارزیابی گام ۰ (برای دیدن پاسخ کلیک کنید)</summary>

**سؤال:** اگر کامپیوتر را ناگهان خاموش کنیم، اطلاعات موجود در کدام بخش پاک می‌شود: دیسک (قفسه کتابخانه) یا RAM (میز کار)؟

**پاسخ:** اطلاعات داخل **RAM (میز کار)** پاک می‌شود؛ به همین دلیل همیشه باید فایل‌ها را با `Ctrl + S` روی **دیسک** ذخیره کنیم.
</details>

**گام بعدی:** [گام ۱: نصب ابزارهای پروژه قدم‌به‌قدم ←](/overgrowth-development-lab/zero-to-hero/01-install-tools-step-by-step/)
"""
    (zdir / "00-computer-from-zero.mdx").write_text(page0.strip() + "\n", encoding="utf-8")

    page1 = """---
title: "گام ۱: نصب ابزارها و آشنایی تصویری با محیط کار"
description: "راهنمای قدم‌به‌قدم نصب VS Code، Git، Python و Obsidian با نمای تصویری محیط کار برای مبتدیان."
sidebar:
  order: 2
---

import { Steps, Aside } from '@astrojs/starlight/components';

در این مرحله، کارگاه شخصی شما را روی ویندوز آماده می‌کنیم. هیچ‌کدام از این ابزارها پولی نیستند و در کمتر از ۱۵ دقیقه نصب می‌شوند.

## هر ابزار دقیقاً به چه دردی می‌خورد؟

| ابزار | تشبیه ساده | کاربرد در این پروژه |
| :--- | :--- | :--- |
| **VS Code** | دفترچه هوشمند رنگی | خواندن و نوشتن کدها و متن‌های پروژه |
| **Git** | ماشین زمان فایل‌ها | دانلود پروژه و ذخیره امن تغییرات |
| **Python** | ماشین‌حساب و دستیار خودکار | اجرای تست‌ها، آزمایشگاه‌ها و ساخت پورتال |
| **Obsidian** | کتابخانه هوشمند متصل به هم | مطالعه تمام درس‌ها با گراف رنگی و یادداشت‌برداری |

## نمای تصویری محیط VS Code و ترمینال

قبل از باز کردن برنامه، این راهنمای تصویری را ببینید تا دقیقاً بدانید هر قسمت صفحه چه کاری انجام می‌دهد:

<figure class="odl-figure">
  <img src="/overgrowth-development-lab/assets/diagrams/setup-workflow-visual.svg" alt="راهنمای تصویری محیط VS Code، نوار پوشه‌ها، ویرایشگر و ترمینال" />
  <figcaption>تصویر ۲: سه بخش اصلی محیط کار در VS Code (نوار پوشه‌ها، ویرایشگر کد و پنجره ترمینال).</figcaption>
</figure>

## نصب قدم‌به‌قدم روی ویندوز

<Steps>
1. **نصب ابزارها:** برنامه `Visual Studio Code`، `Git`، `Python` (حتماً تیک **Add Python to PATH** را در صفحه اول نصب بزنید!) و `Obsidian` را نصب کنید.
2. **باز کردن ترمینال:** کلید ویندوز را بزنید، عبارت `PowerShell` را تایپ کنید و Enter بزنید تا پنجره آبی/مشکی باز شود.
3. **دریافت پروژه:** دستور زیر را کپی کنید، داخل پنجره راست‌کلیک (Paste) کنید و Enter بزنید:
   ```powershell
   git clone https://github.com/F1uxionF1uent/overgrowth-development-lab.git
   cd overgrowth-development-lab
   ```
4. **باز کردن در Obsidian:** برنامه Obsidian را باز کنید، روی **Open folder as vault** کلیک کنید و پوشه `overgrowth-development-lab` را انتخاب کنید تا فایل `HOME.md` و گراف رنگی باز شود.
</Steps>

<Aside type="caution" title="اگر پیام خطا دیدید نترسید!">
اگر نوشت `'python' is not recognized` یعنی در نصب پایتون تیک **Add Python to PATH** را نزده‌اید. کافی است نصب‌کننده پایتون را دوباره باز کنید، گزینه Modify را بزنید و آن تیک را فعال کنید.
</Aside>

**گام بعدی:** [گام ۲: چرخه بازی، اولین اجرا و نقشه ادامه مسیر ←](/overgrowth-development-lab/zero-to-hero/02-first-run-and-game-loop/)
"""
    (zdir / "01-install-tools-step-by-step.mdx").write_text(page1.strip() + "\n", encoding="utf-8")

    page2 = """---
title: "گام ۲: بازی چطور زنده می‌شود؟ (Game Loop و ادامه مسیر)"
description: "درک بصری حلقه بازی، تماشای ویدیوهای پایه و انتخاب مسیر یادگیری در برنامه جامع و مسیر Overgrowth."
sidebar:
  order: 3
---

import { Aside, Card, CardGrid } from '@astrojs/starlight/components';

حالا که محیط کار آماده است، بیایید ببینیم وقتی یک بازی اجرا می‌شود، در پس‌زمینه چه اتفاقی می‌افتد.

<figure class="odl-figure">
  <img src="/overgrowth-development-lab/assets/diagrams/game-loop-visual.svg" alt="نمودار چرخه حلقه بازی در موتور Phoenix" />
  <figcaption>تصویر ۳: حلقه ۶۰ فریم در ثانیه (ورودی ← منطق بازی ← فیزیک ← رندر تصویر و صدا).</figcaption>
</figure>

## ویدیوهای آموزشی کلیدی این مرحله

<div class="odl-video-card">
  <div class="odl-video-meta"><strong>Instructions &amp; Programs — Crash Course Computer Science #8</strong> (برنامه‌ها چطور دستورالعمل‌ها را اجرا می‌کنند؟)</div>
  <div class="odl-video-frame">
    <iframe src="https://www.youtube-nocookie.com/embed/zltgXvg6r3k" title="Crash Course CS #8" loading="lazy" allowfullscreen></iframe>
  </div>
</div>

<div class="odl-video-card">
  <div class="odl-video-meta"><strong>Math for Game Devs [2022, Part 1] — Freya Holmér</strong> (زیباترین آموزش بصری ریاضیات بازی در دنیا)</div>
  <div class="odl-video-frame">
    <iframe src="https://www.youtube-nocookie.com/embed/fjOdtSu4Lm4" title="Freya Holmér Math for Game Devs" loading="lazy" allowfullscreen></iframe>
  </div>
</div>

## از اینجا به بعد کدام مسیر را انتخاب کنم؟

<CardGrid>
  <Card title="مسیر اول: برنامه درسی جامع (U01–U24)" icon="open-book">
    اگر می‌خواهید از پایه علوم کامپیوتر، برنامه‌نویسی، ریاضیات، فیزیک، هوش مصنوعی و طراحی بازی را مستقل از هر موتور یاد بگیرید، از [بخش برنامه درسی جامع](/overgrowth-development-lab/universal/) شروع کنید.
  </Card>
  <Card title="مسیر دوم: ساخت ماد واقعی Overgrowth (C01–C12)" icon="rocket">
    اگر می‌خواهید همزمان با یادگیری، دستتان به کد و موتور واقعی Phoenix بخورد و دنیای White Rim را بسازید، از [بخش مسیر کاربردی Overgrowth](/overgrowth-development-lab/applied/) شروع کنید.
  </Card>
</CardGrid>

<Aside type="note" title="روش پیشنهادی ما">
هر هفته ۲ درس از **برنامه جامع** و ۱ درس عملی از **مسیر Overgrowth** بخوانید و تیک‌های چک‌لیست بالای هر درس را علامت بزنید.
</Aside>
"""
    (zdir / "02-first-run-and-game-loop.mdx").write_text(page2.strip() + "\n", encoding="utf-8")

def main() -> int:
    ap = argparse.ArgumentParser(description="Sync canonical Markdown to Astro Starlight with beginner & media enrichment")
    ap.add_argument("--root", default=".", help="Repository root")
    ap.add_argument("--out", default="portal-astro/src/content/docs", help="Starlight docs directory")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    out = Path(args.out)
    if not out.is_absolute():
        out = root / out
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)

    # Copy hero artwork into portal-astro/public/assets/ if available
    hero_src = root / "assets" / "portal" / "hero-island.png"
    hero_dst = root / "portal-astro" / "public" / "assets" / "hero-island.png"
    if hero_src.exists():
        hero_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(hero_src, hero_dst)

    by_lesson, by_module = build_resource_index(root)
    write_zero_to_hero_track(out)

    synced = 0
    enriched_lessons = 0
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d not in SKIP_DIRS and not d.startswith("."))
        for f in sorted(fns):
            if not f.lower().endswith(".md"):
                continue
            p = Path(dp) / f
            rel = p.relative_to(root).as_posix()
            raw = p.read_text(encoding="utf-8", errors="replace")
            meta, body = parse_fm_and_body(raw)
            title = meta.get("title", "")
            if not title:
                m = re.search(r"^\s*#\s+(.+)$", body, re.M)
                title = re.sub(r"[`*_]", "", m.group(1)).strip() if m else p.stem
            desc = meta.get("description", "")
            if not desc:
                plain = re.sub(r"```[\s\S]*?```", " ", body)
                plain = re.sub(r"[#*_`>\[\]\(\)|]", " ", plain)
                desc = re.sub(r"\s+", " ", plain).strip()[:140] or title

            dst_rel = section_slug(rel)
            if rel.lower() == "readme.md":
                dst_rel = "start/readme-repo.md"
            dst = out / dst_rel
            dst.parent.mkdir(parents=True, exist_ok=True)

            body_clean = convert_wikilinks(body)
            lesson_id, module_id = detect_lesson_and_module(rel)
            is_lesson = (rel.startswith("curriculum/modules/") or rel.startswith("curriculum/universal/")) and not rel.endswith("README.md")

            if is_lesson:
                matched = []
                if lesson_id and lesson_id in by_lesson:
                    matched.extend(by_lesson[lesson_id])
                if module_id and module_id in by_module:
                    matched.extend(by_module[module_id])
                top_md, bottom_md = build_enrichment_markdown(rel, title, lesson_id, module_id, matched)
                body_clean = top_md + body_clean + "\n" + bottom_md
                enriched_lessons += 1

            frontmatter = f"---\ntitle: {yaml_escape(title)}\ndescription: {yaml_escape(desc)}\n---\n\n"
            dst.write_text(frontmatter + body_clean, encoding="utf-8")
            synced += 1

    # Write Starlight splash landing page (index.mdx)
    index_mdx = """---
title: آزمایشگاه توسعه و پورتال دانش Overgrowth
description: پورتال یادگیری از صفرِ صفر تا بازی‌سازی حرفه‌ای؛ شامل مسیر مبتدیان مطلق، ۱۷۳ درس، ویدیو، کتاب، نمودارهای بصری و ویلت Obsidian.
template: splash
hero:
  title: از صفرِ صفر تا ساخت بازی کامل
  tagline: پورتال آموزشی زنده و تعاملی به زبان ساده فارسی؛ حتی اگر هیچ پیش‌زمینه‌ای در کامپیوتر ندارید، قدم‌به‌قدم با ویدیو، نمودارهای بصری، کتاب‌های رایگان و تمرین عملی جلو بروید.
  image:
    file: ../../../public/assets/hero-island.png
    alt: جزیره معلق بازالتی بر فراز ابرها
  actions:
    - text: شروع از صفرِ صفر (مبتدی مطلق)
      link: ./zero-to-hero/00-computer-from-zero/
      icon: left-arrow
    - text: برنامه درسی جامع (U01–U24)
      link: ./universal/
      variant: secondary
---

import { Card, CardGrid } from '@astrojs/starlight/components';

<CardGrid stagger>
  <Card title="شروع از صفرِ صفر (بدون پیش‌زمینه)" icon="sun">
    از شناخت فایل و پوشه تا نصب ابزارها و درک حلقه بازی با نمودارهای فارسی، ویدیوهای تعبیه‌شده و تمرین‌های ۲ دقیقه‌ای.
  </Card>
  <Card title="برنامه درسی جامع (U01–U24)" icon="open-book">
    ۲۴ حوزه کامل بازی‌سازی با چک‌لیست پیشرفت تعاملی، ویدیوهای آموزشی، کتاب‌های مرجع و خودارزیابی در هر درس.
  </Card>
  <Card title="مسیر کاربردی Overgrowth (C01–C12)" icon="rocket">
    ۱۰۱ درس عملی ساخت ماد و تبدیل کامل White Rim روی موتور Phoenix همراه با منابع تطبیق‌داده‌شده هر مرحله.
  </Card>
  <Card title="ویلت آماده Obsidian + Wiki.js محلی" icon="puzzle">
    کل محتوا همزمان به‌عنوان یک Obsidian Vault با گراف رنگی و همچنین با امکان اجرای محلی Wiki.js در دسترس است.
  </Card>
</CardGrid>
"""
    (out / "index.mdx").write_text(index_mdx.strip() + "\n", encoding="utf-8")
    print(json.dumps({
        "starlight_docs_synced": synced,
        "enriched_lessons_with_media_and_checklists": enriched_lessons,
        "zero_to_hero_pages": 3,
        "hero_copied": hero_src.exists()
    }, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
