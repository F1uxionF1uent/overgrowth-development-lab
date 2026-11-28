#!/usr/bin/env python3
"""
Configure repository as a unified, Persian RTL Obsidian Vault.
- Creates .obsidian/ configuration, color-coded Graph View, and Persian RTL reading CSS snippet.
- Generates HOME.md and domain Maps of Content (MOCs) including Unified Course and Atomic Concepts.
"""
from __future__ import annotations
import argparse, json, os, re
from collections import defaultdict
from pathlib import Path

SKIP_DIRS = {".git", ".github", ".obsidian", "node_modules", "__pycache__", "dist", "_site", "site", "upstream", "portal-astro", "wikijs"}

OBSIDIAN_RTL_CSS = """
.markdown-preview-view,
.markdown-source-view.mod-cm6 .cm-scroller {
  font-family: "Vazirmatn", "IRANSans", "Segoe UI", Tahoma, sans-serif;
  line-height: 1.85;
  letter-spacing: 0 !important;
}
.markdown-preview-sizer,
.cm-contentContainer {
  max-width: 72ch !important;
  margin-inline: auto;
}
.markdown-preview-view pre,
.markdown-preview-view code,
.cm-line.HyperMD-codeblock {
  direction: ltr !important;
  text-align: left !important;
  font-family: "JetBrains Mono", Consolas, monospace;
}
.math-block, .math-inline {
  direction: ltr !important;
  unicode-bidi: isolate;
}
"""

def extract_h1(p: Path) -> str:
    txt = p.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"^\s*#\s+(.+)$", txt, re.M)
    return re.sub(r"[`*_]", "", m.group(1)).strip() if m else p.stem

def main() -> int:
    ap = argparse.ArgumentParser(description="Configure repository as a Persian RTL Obsidian Vault")
    ap.add_argument("--root", default=".", help="Repository root")
    args = ap.parse_args()
    root = Path(args.root).resolve()

    obs = root / ".obsidian"
    snippets = obs / "snippets"
    snippets.mkdir(parents=True, exist_ok=True)

    (obs / "app.json").write_text(json.dumps({
        "alwaysUpdateLinks": True,
        "useMarkdownLinks": False,
        "newLinkFormat": "shortest",
        "readableLineLength": True,
        "showLineNumber": True,
        "rightToLeft": True,
        "attachmentFolderPath": "assets",
        "userIgnoreFilters": ["portal-astro/", "_site/", "dist/", "upstream/", "node_modules/"]
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    (obs / "appearance.json").write_text(json.dumps({
        "accentColor": "#119da4",
        "enabledCssSnippets": ["persian-reading-rtl"],
        "textFontFamily": "Vazirmatn, Tahoma",
        "monospaceFontFamily": "JetBrains Mono, Consolas",
        "baseFontSize": 16
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    (obs / "graph.json").write_text(json.dumps({
        "showTags": True,
        "showAttachments": False,
        "hideUnresolved": False,
        "showOrphans": True,
        "colorGroups": [
            {"query": "path:course", "color": {"a": 1, "rgb": 1154468}},
            {"query": "path:knowledge/concepts", "color": {"a": 1, "rgb": 14257183}},
            {"query": "path:curriculum", "color": {"a": 1, "rgb": 4748093}},
            {"query": "path:design", "color": {"a": 1, "rgb": 9857489}},
            {"query": "path:engineering", "color": {"a": 1, "rgb": 2918288}},
            {"query": "path:audit", "color": {"a": 1, "rgb": 12597547}}
        ]
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    (snippets / "persian-reading-rtl.css").write_text(OBSIDIAN_RTL_CSS.strip() + "\n", encoding="utf-8")

    groups: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d not in SKIP_DIRS and not d.startswith("."))
        for f in sorted(fns):
            if not f.lower().endswith(".md"):
                continue
            p = Path(dp) / f
            rel = p.relative_to(root).as_posix()
            if rel.startswith("MOC-") or rel == "HOME.md":
                continue
            title = extract_h1(p)
            wiki_target = rel[:-3]
            if rel.startswith("course/"):
                groups["course"].append((wiki_target, title))
            elif rel.startswith("knowledge/concepts/"):
                groups["concepts"].append((wiki_target, title))
            elif rel.startswith("curriculum/universal/"):
                groups["universal"].append((wiki_target, title))
            elif rel.startswith("curriculum/modules/"):
                groups["applied"].append((wiki_target, title))
            elif rel.startswith("design/") or rel.startswith("engineering/"):
                groups["design_eng"].append((wiki_target, title))
            elif rel.startswith("research/") or rel.startswith("knowledge/") or rel.startswith("audit/") or rel.startswith("reports/"):
                groups["research_audit"].append((wiki_target, title))

    home_lines = [
        "---",
        "title: خانه ویلت آزمایشگاه Overgrowth",
        "tags: [moc, home, unified-course]",
        "---",
        "",
        "# خانه ویلت دانش — Overgrowth Development Lab",
        "",
        "## نقطه شروع اصلی (دوره یکپارچه از صفرِ صفر)",
        "- [[SYLLABUS|نقشه کامل دوره یکپارچه (فصل ۰ تا ۱۲)]]",
        f"- [[MOC-Unified-Course|فهرست تمام درس‌های دوره یکپارچه]] ({len(groups['course'])} سند)",
        f"- [[MOC-Concepts|بانک کارت‌های مفهوم اتمی (واژه‌نامه زنده)]] ({len(groups['concepts'])} کارت)",
        "",
        "## آرشیو و مستندات فنی پروژه",
        f"- [[MOC-Design-Engine|طراحی بازی و مهندسی موتور Phoenix]] ({len(groups['design_eng'])} سند)",
        f"- [[MOC-Research-Audit|پژوهش، گراف دانش و ممیزی]] ({len(groups['research_audit'])} سند)",
        f"- [[MOC-Universal|مسیر جامع مرجع قبلی (U01–U24)]] ({len(groups['universal'])} سند)",
        f"- [[MOC-Overgrowth|مسیر کاربردی مرجع قبلی (C01–C12)]] ({len(groups['applied'])} سند)",
    ]
    (root / "HOME.md").write_text("\n".join(home_lines) + "\n", encoding="utf-8")

    mocs = {
        "MOC-Unified-Course.md": ("دوره یکپارچه (از صفرِ صفر تا انتشار)", groups["course"]),
        "MOC-Concepts.md": ("کارت‌های مفهوم اتمی (واژه‌نامه زنده)", groups["concepts"]),
        "MOC-Universal.md": ("مسیر جامع مرجع قبلی (U01–U24)", groups["universal"]),
        "MOC-Overgrowth.md": ("مسیر کاربردی مرجع قبلی (C01–C12)", groups["applied"]),
        "MOC-Design-Engine.md": ("طراحی بازی و مهندسی موتور Phoenix", groups["design_eng"]),
        "MOC-Research-Audit.md": ("پژوهش، گراف دانش و ممیزی", groups["research_audit"]),
    }
    for fname, (heading, items) in mocs.items():
        lines = ["---", f"title: {heading}", "tags: [moc]", "---", "", f"# {heading}", "", "بازگشت به [[HOME|خانه ویلت]]", ""]
        for target, title in items:
            lines.append(f"- [[{target}|{title}]]")
        (root / fname).write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(json.dumps({
        "vault_configured": True,
        "mocs_created": ["HOME.md"] + list(mocs.keys()),
        "course_notes": len(groups["course"]),
        "concept_cards": len(groups["concepts"])
    }, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
