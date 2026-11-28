#!/usr/bin/env python3
"""
Sync canonical repository Markdown files into Astro Starlight src/content/docs/
with guaranteed Starlight YAML frontmatter, Persian orthography polish, and clean slugs.
"""
from __future__ import annotations
import argparse, json, os, re, shutil
from pathlib import Path

SKIP_DIRS = {".git", ".github", ".obsidian", "node_modules", "__pycache__", "dist", "_site", "site", "upstream", "portal-astro", "wikijs"}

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
    # Convert [[path|Label]] or [[path]] to readable links/labels for Starlight
    def _wl(m: re.Match[str]) -> str:
        inner = m.group(1)
        if "|" in inner:
            target, label = inner.split("|", 1)
        else:
            target, label = inner, inner.split("/")[-1]
        return f"**{label.strip()}**"
    return re.sub(r"\[\[([^\]]+)\]\]", _wl, body)

def main() -> int:
    ap = argparse.ArgumentParser(description="Sync canonical Markdown to Astro Starlight content collection")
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

    synced = 0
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
            # Avoid duplicate index collision at root
            if rel.lower() == "readme.md":
                dst_rel = "start/readme-repo.md"
            dst = out / dst_rel
            dst.parent.mkdir(parents=True, exist_ok=True)

            body_clean = convert_wikilinks(body)
            frontmatter = f"---\ntitle: {yaml_escape(title)}\ndescription: {yaml_escape(desc)}\n---\n\n"
            dst.write_text(frontmatter + body_clean, encoding="utf-8")
            synced += 1

    # Write Starlight splash landing page (index.mdx)
    index_mdx = """---
title: آزمایشگاه توسعه و پورتال دانش Overgrowth
description: پورتال مطالعه انسانی، برنامه درسی جامع ۲۴حوزه‌ای، مسیر کاربردی Overgrowth و ویلت آبسیدین.
template: splash
hero:
  title: آزمایشگاه توسعه و پورتال دانش Overgrowth
  tagline: طراحی‌شده برای مطالعه عمیق انسانی به زبان فارسی؛ همگام با ویلت Obsidian، شامل ۱۷۳ درس جامع و کاربردی، گراف دانش و گزارش‌های ممیزی.
  image:
    file: ../../../public/assets/hero-island.png
    alt: جزیره معلق بازالتی بر فراز ابرها
  actions:
    - text: شروع از اینجا (Start Here)
      link: ./start/start-here/
      icon: left-arrow
    - text: برنامه درسی جامع (U01–U24)
      link: ./universal/
      variant: secondary
---

import { Card, CardGrid } from '@astrojs/starlight/components';

<CardGrid stagger>
  <Card title="برنامه درسی جامع (U01–U24)" icon="open-book">
    ۲۴ حوزه مستقل از موتور برای تسلط عمیق بر علوم کامپیوتر، ریاضیات بازی، فیزیک، گرافیک، هوش مصنوعی و طراحی سیستم‌ها.
  </Card>
  <Card title="مسیر کاربردی Overgrowth (C01–C12)" icon="rocket">
    ۱۰۱ درس تخصصی مادسازی، مهندسی معکوس Phoenix Engine، AngelScript و ساخت تبدیل کامل White Rim.
  </Card>
  <Card title="ویلت آماده Obsidian" icon="puzzle">
    کل مخزن به‌عنوان یک Obsidian Vault با فایل `HOME.md`، نقشه‌های محتوا (MOC)، گراف رنگی و اسنیپت تایپوگرافی فارسی آماده است.
  </Card>
  <Card title="معماری خوانش انسانی فارسی" icon="star">
    تایپوگرافی استاندارد Vazirmatn، ارتفاع خط بهینه، عرض ستون خوانش ۶۸ کاراکتر، ایزوله‌سازی کد و فرمول‌های KaTeX و تم روشن/تاریک.
  </Card>
</CardGrid>
"""
    (out / "index.mdx").write_text(index_mdx.strip() + "\n", encoding="utf-8")
    print(json.dumps({"starlight_docs_synced": synced, "hero_copied": hero_src.exists()}, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
