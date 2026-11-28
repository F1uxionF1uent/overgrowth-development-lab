#!/usr/bin/env python3
"""
Unified Course + Obsidian Wikilink + Beginner/Media Enrichment Sync for Astro Starlight
- Builds a full Obsidian stem/path lookup table so [[wikilink|Label]] resolves to real clickable Starlight URLs.
- Syncs course/ (Unified Mastery Track) and knowledge/concepts/ (Atomic Concept Cards) alongside existing tracks.
- Enriches lesson pages with interactive checklists, YouTube embeds, books, and self-checks.
"""
from __future__ import annotations
import argparse, html, json, os, re, shutil
from collections import defaultdict
from pathlib import Path

SKIP_DIRS = {
    ".git", ".github", ".obsidian", "node_modules", "__pycache__",
    "dist", "_site", "site", "upstream", "portal-astro", "wikijs", "templates"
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
        if rel.lower() == "readme.md":
            return "start/readme-repo.md"
        return f"start/{rel}"
    if parts[0] == "curriculum":
        if len(parts) > 2 and parts[1] in {"universal", "competencies", "learning-paths", "mappings", "specializations"}:
            return f"universal/{'/'.join(parts[1:])}"
        return f"applied/{'/'.join(parts[1:])}"
    return rel

def starlight_url_from_dst(dst_rel: str, base: str = "/overgrowth-development-lab") -> str:
    no_ext = re.sub(r"\.(md|mdx)$", "", dst_rel, flags=re.I)
    if no_ext.lower().endswith("/readme"):
        no_ext = no_ext[:-6]
    elif no_ext.lower().endswith("/index"):
        no_ext = no_ext[:-5]
    slug = no_ext.lower().replace(".", "").strip("/")
    return f"{base}/{slug}/"

def resolve_wikilinks(body: str, lookup: dict[str, str]) -> str:
    def _wl(m: re.Match[str]) -> str:
        inner = m.group(1).strip()
        if "|" in inner:
            target, label = inner.split("|", 1)
        else:
            target, label = inner, inner.split("/")[-1]
        t_clean = target.strip().replace("\\", "/")
        t_noext = re.sub(r"\.md$", "", t_clean, flags=re.I)
        stem = t_noext.split("/")[-1].lower()
        url = lookup.get(t_noext.lower()) or lookup.get(stem)
        if url:
            return f"[{label.strip()}]({url})"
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
    m_les = re.search(r"\b([CMU]\d{2}\.\d{2})\b", rel, re.I)
    m_mod = re.search(r"\b([CMU]\d{2})\b", rel, re.I)
    return (m_les.group(1).upper() if m_les else None, m_mod.group(1).upper() if m_mod else None)

def build_enrichment_markdown(rel: str, lesson_id: str | None, module_id: str | None, resources: list[dict]) -> tuple[str, str]:
    stage_label = lesson_id or module_id or "درس"
    safe_id = re.sub(r"[^a-zA-Z0-9_-]", "_", rel)
    top_block = f"""
<div class="odl-checklist" data-lesson-key="{safe_id}">
  <div class="odl-checklist-title">چک‌لیست پیشرفت شما در {stage_label} (ذخیره خودکار در مرورگر)</div>
  <label><input type="checkbox" data-step="read" /> ۱. متن اصلی و مثال‌های این مرحله را خواندم</label>
  <label><input type="checkbox" data-step="media" /> ۲. مفاهیم پیش‌نیاز و منابع تکمیلی را بررسی کردم</label>
  <label><input type="checkbox" data-step="practice" /> ۳. تمرین یا تغییر کد را روی سیستم خودم امتحان کردم</label>
  <label><input type="checkbox" data-step="review" /> ۴. می‌توانم هدف این مرحله را به زبان ساده توضیح دهم</label>
</div>

"""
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

    if not (videos or books or courses or web_docs):
        return top_block, ""

    bottom_parts = ["\n---\n", "## منابع چندرسانه‌ای و مطالعه اختیاری بیشتر\n"]
    if videos:
        bottom_parts.append("### ویدیوهای آموزشی مرتبط\n")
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
                au_str = f" — {v.get('authors')}" if v.get("authors") else ""
                bottom_parts.append(f"- **[{v.get('title')}]({u})**{au_str}\n")
    if books:
        bottom_parts.append("\n### کتاب‌های مرجع\n")
        for b in books[:4]:
            u = (b.get("access_url") or b.get("canonical_url") or b.get("purchase_url") or "").strip()
            au = f" — {b.get('authors')}" if b.get("authors") else ""
            link = f"[{b.get('title')}]({u})" if u else str(b.get("title"))
            bottom_parts.append(f"- **{link}**{au}\n")
    if courses or web_docs:
        bottom_parts.append("\n### دوره‌ها و مستندات تکمیلی\n")
        for w in (courses + web_docs)[:5]:
            u = (w.get("access_url") or w.get("canonical_url") or "").strip()
            link = f"[{w.get('title')}]({u})" if u else str(w.get("title"))
            bottom_parts.append(f"- {link}\n")

    return top_block, "\n".join(bottom_parts)

def main() -> int:
    ap = argparse.ArgumentParser(description="Sync Unified Course + Obsidian Vault to Astro Starlight")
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

    # First pass: collect all markdown files and build wikilink lookup
    all_md: list[Path] = []
    lookup: dict[str, str] = {}
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d not in SKIP_DIRS and not d.startswith("."))
        for f in sorted(fns):
            if not f.lower().endswith(".md"):
                continue
            p = Path(dp) / f
            rel = p.relative_to(root).as_posix()
            all_md.append(p)
            dst_rel = section_slug(rel)
            url = starlight_url_from_dst(dst_rel)
            no_ext = rel[:-3].lower()
            lookup[no_ext] = url
            stem = p.stem.lower()
            if stem not in lookup or rel.startswith(("course/", "knowledge/concepts/")):
                lookup[stem] = url

    by_lesson, by_module = build_resource_index(root)

    synced = 0
    enriched = 0
    for p in all_md:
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
        dst = out / dst_rel
        dst.parent.mkdir(parents=True, exist_ok=True)

        body_clean = resolve_wikilinks(body, lookup)
        lesson_id, module_id = detect_lesson_and_module(rel)
        is_lesson = (
            (rel.startswith("course/") and "/M" in rel and not rel.endswith("README.md") and "/solutions/" not in rel)
            or ((rel.startswith("curriculum/modules/") or rel.startswith("curriculum/universal/")) and not rel.endswith("README.md"))
        )

        if is_lesson:
            matched = []
            if lesson_id and lesson_id in by_lesson:
                matched.extend(by_lesson[lesson_id])
            if module_id and module_id in by_module:
                matched.extend(by_module[module_id])
            top_md, bottom_md = build_enrichment_markdown(rel, lesson_id, module_id, matched)
            body_clean = top_md + body_clean + "\n" + bottom_md
            enriched += 1

        frontmatter = f"---\ntitle: {yaml_escape(title)}\ndescription: {yaml_escape(desc)}\n---\n\n"
        dst.write_text(frontmatter + body_clean, encoding="utf-8")
        synced += 1

    # Landing page pointing directly to Unified Course M00.01 & Syllabus
    index_mdx = """---
title: دوره یکپارچه بازی‌سازی و پروژه Overgrowth
description: از صفرِ صفر کامپیوتر تا ساخت ماد و بازی کامل روی موتور Phoenix؛ شامل درس‌های خودبسنده، کارت‌های مفهوم اتمی و ویلت Obsidian.
template: splash
hero:
  title: از صفرِ صفر تا ساخت بازی کامل
  tagline: یک دوره یکپارچه، خودبسنده و گام‌به‌گام به زبان ساده فارسی؛ بدون نیاز به پیش‌زمینه قبلی و متصل به ویلت Obsidian.
  image:
    file: ../../../public/assets/hero-island.png
    alt: جزیره معلق بازالتی بر فراز ابرها
  actions:
    - text: شروع فصل ۰ (درس اول از صفرِ صفر)
      link: ./course/m00-foundations-and-setup/m0001-how-computers-run-games/
      icon: left-arrow
    - text: نقشه کامل دوره یکپارچه
      link: ./course/syllabus/
      variant: secondary
---

import { Card, CardGrid } from '@astrojs/starlight/components';

<CardGrid stagger>
  <Card title="فصل ۰: شروع از صفرِ صفر" icon="sun">
    از شناخت فایل، پوشه و ترمینال تا نصب VS Code، Git، Obsidian و بالا آوردن ماد White Rim در بازی Overgrowth.
  </Card>
  <Card title="کارت‌های مفهوم اتمی (بدون ارجاع اجباری)" icon="open-book">
    هر اصطلاح فنی یک کارت توضیح ساده با تشبیه روزمره داخل همین ویلت دارد تا هیچ‌وقت مجبور به جستجوی پراکنده نشوید.
  </Card>
  <Card title="تمرین واقعی روی پروژه White Rim" icon="rocket">
    هر مفهوم بلافاصله روی فایل‌های واقعی `mod.xml`، `floating_arena.xml` و `arena.as` پیاده‌سازی و آزمایش می‌شود.
  </Card>
  <Card title="ویلت یکپارچه Obsidian + وب" icon="puzzle">
    لینک‌های `[[wikilink]]` هم در گراف Obsidian و هم به‌صورت لینک‌های واقعی قابل کلیک در وب‌سایت کار می‌کنند.
  </Card>
</CardGrid>
"""
    (out / "index.mdx").write_text(index_mdx.strip() + "\n", encoding="utf-8")
    print(json.dumps({
        "starlight_docs_synced": synced,
        "enriched_lessons": enriched,
        "wikilinks_indexed": len(lookup)
    }, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
