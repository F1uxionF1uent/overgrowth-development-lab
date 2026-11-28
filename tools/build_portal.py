#!/usr/bin/env python3
"""
Overgrowth Development Lab — Static Knowledge Portal Generator
Zero-dependency Python 3 static site generator that builds the bilingual (Persian RTL / English LTR)
GitHub Pages Knowledge Portal directly from canonical repository Markdown, JSON, JSONL, and CSV files.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import html
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote


REPO_URL_DEFAULT = "https://github.com/F1uxionF1uent/overgrowth-development-lab"

SKIP_DIRS = {
    ".git",
    ".github",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".venv",
    "venv",
    "dist",
    "_site",
    "site",
    "upstream",
}

SECTIONS = [
    ("start", "شروع و دید کلی", "Start Here", "نقطه شروع، نقشه راه و راهنمای آزمایشگاه"),
    ("universal", "برنامه درسی جامع (U01–U24)", "Universal Mastery", "۲۴ حوزه مستقل از موتور برای تسلط کامل بر بازی‌سازی"),
    ("applied", "مسیر کاربردی Overgrowth (C01–C12)", "Applied Track", "۱۰۱ درس تخصصی مادسازی و تبدیل کامل روی Phoenix Engine"),
    ("design", "طراحی بازی و جهان‌سازی", "Design Bibles", "GDD، TDD، جهان، روایت، شخصیت‌ها و سیستم مبارزه"),
    ("engineering", "معماری و مهندسی موتور", "Engineering", "تحلیل سورس، کاتالوگ API، گراف‌ها و پایپ‌لاین دارایی"),
    ("labs", "آزمایشگاه‌ها و Manim", "Labs & Visuals", "آزمایشگاه‌های اجرایی، نمودارها و صحنه‌های بصری‌سازی"),
    ("research", "پژوهش و یادداشت‌ها", "Research", "روش‌شناسی پژوهش، نقد منابع و یادداشت‌های مطالعه"),
    ("audit", "ممیزی و اعتبارسنجی", "Audit & QA", "گزارش ممیزی فاز ۲، اقدامات اصلاحی و ماتریس ردیابی"),
    ("reports", "گزارش‌ها و وضعیت پروژه", "Reports & Ops", "گزارش پیشرفت، تست‌های بومی و وضعیت کارها"),
]

SECTION_META = {s[0]: {"fa": s[1], "en": s[2], "desc": s[3]} for s in SECTIONS}


def get_git_sha(root: Path) -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(root),
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        return out or "main"
    except Exception:
        return "main"


def get_git_branch(root: Path) -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=str(root),
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        return out or "main"
    except Exception:
        return "main"


def classify_section(rel_posix: str) -> str:
    parts = rel_posix.split("/")
    top = parts[0] if len(parts) > 1 else ""
    if not top:
        return "start"
    if top == "curriculum":
        sub = parts[1] if len(parts) > 2 else ""
        if sub in {"universal", "competencies", "learning-paths", "mappings", "specializations"}:
            return "universal"
        return "applied"
    if top in {"design", "engineering", "research", "audit", "reports"}:
        return top
    if top in {"labs", "visualizations", "experiments", "assessments"}:
        return "labs"
    if top in {"knowledge"}:
        return "research"
    if top in {"workspace"}:
        return "reports"
    return "start"


def strip_frontmatter(text: str) -> tuple[dict[str, str], str]:
    meta: dict[str, str] = {}
    if text.startswith("---\n") or text.startswith("---\r\n"):
        lines = text.splitlines()
        end_idx = None
        for i in range(1, min(len(lines), 80)):
            if lines[i].strip() == "---":
                end_idx = i
                break
        if end_idx is not None:
            for line in lines[1:end_idx]:
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip().lower()] = v.strip().strip('"').strip("'")
            return meta, "\n".join(lines[end_idx + 1 :])
    return meta, text


def extract_title(rel_posix: str, meta: dict[str, str], body: str) -> str:
    if meta.get("title"):
        return meta["title"]
    for line in body.splitlines():
        m = re.match(r"^\s*#\s+(.+?)\s*$", line)
        if m:
            return re.sub(r"[`*_]", "", m.group(1)).strip()
    stem = Path(rel_posix).stem
    return stem.replace("-", " ").replace("_", " ")


def slugify_heading(text: str) -> str:
    clean = re.sub(r"<[^>]+>", "", text)
    clean = re.sub(r"[^\w\u0600-\u06FF\s-]", "", clean).strip().lower()
    clean = re.sub(r"[\s]+", "-", clean)
    return clean or "section"


def rel_href(from_html: str, to_html: str) -> str:
    from_dir = posixpath.dirname(from_html)
    if not from_dir:
        return to_html
    return posixpath.relpath(to_html, from_dir)


def make_output_html_path(rel_posix: str) -> str:
    p = rel_posix
    if p.lower().endswith(".md"):
        p = p[:-3] + ".html"
    return f"pages/{p}"


def render_inline(
    text: str,
    current_src_rel: str,
    current_out_rel: str,
    md_to_out: dict[str, str],
    repo_url: str,
    git_ref: str,
) -> str:
    # Protect inline code spans first
    code_tokens: list[str] = []

    def _save_code(m: re.Match[str]) -> str:
        idx = len(code_tokens)
        code_tokens.append(f'<code dir="ltr">{html.escape(m.group(1))}</code>')
        return f"\x00CODE{idx}\x00"

    s = re.sub(r"`([^`]+)`", _save_code, text)
    s = html.escape(s)

    # Images ![alt](url)
    def _img(m: re.Match[str]) -> str:
        alt = m.group(1)
        url = html.unescape(m.group(2)).strip()
        if url.startswith(("http://", "https://", "data:")):
            return f'<img src="{html.escape(url)}" alt="{alt}" loading="lazy" />'
        return f'<span class="asset-ref" dir="ltr">[Image: {html.escape(url)}]</span>'

    s = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", _img, s)

    # Links [label](url)
    def _link(m: re.Match[str]) -> str:
        label = m.group(1)
        raw_url = html.unescape(m.group(2)).strip()
        if not raw_url:
            return label
        if raw_url.startswith("#"):
            return f'<a href="{html.escape(raw_url)}">{label}</a>'
        if raw_url.startswith(("http://", "https://", "mailto:")):
            return f'<a href="{html.escape(raw_url)}" target="_blank" rel="noopener noreferrer">{label}</a>'
        anchor = ""
        path_part = raw_url
        if "#" in raw_url:
            path_part, anchor = raw_url.split("#", 1)
            anchor = "#" + anchor
        path_part = unquote(path_part)
        base_dir = posixpath.dirname(current_src_rel)
        resolved = posixpath.normpath(posixpath.join(base_dir, path_part)) if base_dir else posixpath.normpath(path_part)
        resolved = resolved.lstrip("./")
        if resolved in md_to_out:
            href = rel_href(current_out_rel, md_to_out[resolved]) + anchor
            return f'<a href="{html.escape(href)}">{label}</a>'
        # Fallback to GitHub blob URL for non-markdown repo files (scripts, json, csv, etc.)
        gh_url = f"{repo_url}/blob/{git_ref}/{quote(resolved)}{anchor}"
        return f'<a href="{html.escape(gh_url)}" target="_blank" rel="noopener noreferrer">{label}</a>'

    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _link, s)

    # Bold & italic
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"__([^_]+)__", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)

    # Restore inline code
    for idx, tok in enumerate(code_tokens):
        s = s.replace(f"\x00CODE{idx}\x00", tok)
    return s


def markdown_to_html(
    md_text: str,
    current_src_rel: str,
    current_out_rel: str,
    md_to_out: dict[str, str],
    repo_url: str,
    git_ref: str,
) -> tuple[str, list[tuple[int, str, str]]]:
    lines = md_text.splitlines()
    out: list[str] = []
    toc: list[tuple[int, str, str]] = []
    used_slugs: Counter[str] = Counter()

    i = 0
    n = len(lines)
    in_ul = False
    in_ol = False

    def close_lists() -> None:
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    while i < n:
        line = lines[i]
        stripped = line.strip()

        # Fenced code block
        if stripped.startswith("```"):
            close_lists()
            lang = stripped[3:].strip().lower()
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            code_str = "\n".join(code_lines)
            if lang == "mermaid":
                out.append(f'<div class="mermaid" dir="ltr">{html.escape(code_str)}</div>')
            else:
                badge = f'<span class="code-lang">{html.escape(lang or "text")}</span>'
                out.append(
                    f'<div class="code-wrap" dir="ltr"><div class="code-bar">{badge}'
                    f'<button class="copy-btn" type="button" onclick="copyCode(this)">Copy</button></div>'
                    f'<pre><code class="language-{html.escape(lang or "text")}">{html.escape(code_str)}</code></pre></div>'
                )
            continue

        # Blank line
        if not stripped:
            close_lists()
            i += 1
            continue

        # Horizontal rule
        if re.match(r"^([-*_])\1{2,}\s*$", stripped):
            close_lists()
            out.append("<hr />")
            i += 1
            continue

        # Headings
        hm = re.match(r"^(#{1,6})\s+(.+?)\s*#*$", stripped)
        if hm:
            close_lists()
            level = len(hm.group(1))
            raw_heading = hm.group(2).strip()
            slug = slugify_heading(raw_heading)
            used_slugs[slug] += 1
            if used_slugs[slug] > 1:
                slug = f"{slug}-{used_slugs[slug]}"
            if level in (2, 3):
                toc.append((level, slug, re.sub(r"[`*_]", "", raw_heading)))
            rendered = render_inline(raw_heading, current_src_rel, current_out_rel, md_to_out, repo_url, git_ref)
            out.append(f'<h{level} id="{html.escape(slug)}">{rendered}</h{level}>')
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            close_lists()
            bq_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                bq_lines.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            inner = "<br />".join(
                render_inline(l, current_src_rel, current_out_rel, md_to_out, repo_url, git_ref) for l in bq_lines
            )
            out.append(f"<blockquote>{inner}</blockquote>")
            continue

        # Markdown Table
        if "|" in stripped and i + 1 < n and re.match(r"^\s*\|?[\s:-]+\|[\s|:-]*$", lines[i + 1]):
            close_lists()
            header_cells = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            body_rows: list[list[str]] = []
            while i < n and "|" in lines[i] and lines[i].strip():
                body_rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            out.append('<div class="table-wrap"><table><thead><tr>')
            for hc in header_cells:
                out.append(
                    f"<th>{render_inline(hc, current_src_rel, current_out_rel, md_to_out, repo_url, git_ref)}</th>"
                )
            out.append("</tr></thead><tbody>")
            for row in body_rows:
                out.append("<tr>")
                for idx_c in range(len(header_cells)):
                    val = row[idx_c] if idx_c < len(row) else ""
                    out.append(
                        f"<td>{render_inline(val, current_src_rel, current_out_rel, md_to_out, repo_url, git_ref)}</td>"
                    )
                out.append("</tr>")
            out.append("</tbody></table></div>")
            continue

        # Unordered list
        ulm = re.match(r"^\s*[-*+]\s+(.+)$", line)
        if ulm:
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            item_html = render_inline(ulm.group(1), current_src_rel, current_out_rel, md_to_out, repo_url, git_ref)
            out.append(f"<li>{item_html}</li>")
            i += 1
            continue

        # Ordered list
        olm = re.match(r"^\s*\d+\.\s+(.+)$", line)
        if olm:
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            item_html = render_inline(olm.group(1), current_src_rel, current_out_rel, md_to_out, repo_url, git_ref)
            out.append(f"<li>{item_html}</li>")
            i += 1
            continue

        # Paragraph
        close_lists()
        para_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt.startswith(("#", "```", ">"))
                or re.match(r"^[-*+]\s+", nxt)
                or re.match(r"^\d+\.\s+", nxt)
                or re.match(r"^([-*_])\1{2,}\s*$", nxt)
            ):
                break
            para_lines.append(nxt)
            i += 1
        para_html = render_inline(" ".join(para_lines), current_src_rel, current_out_rel, md_to_out, repo_url, git_ref)
        out.append(f"<p>{para_html}</p>")

    close_lists()
    return "\n".join(out), toc


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.exists():
        return rows
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.strip()
            if not s:
                continue
            try:
                rows.append(json.loads(s))
            except Exception:
                continue
    return rows


def load_json(path: Path) -> Any:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return None


def load_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", errors="replace", newline="") as f:
        return list(csv.DictReader(f))


CSS_CONTENT = r"""
:root {
  --bg: #f4f7f5;
  --surface: #ffffff;
  --surface-alt: #ebf1ee;
  --ink: #16212b;
  --muted: #4b5d6c;
  --border: #d5e0da;
  --moss: #48733d;
  --moss-soft: #e7f0e4;
  --cyan: #119da4;
  --cyan-soft: #e2f5f6;
  --amber: #d98c1f;
  --amber-soft: #fdf2df;
  --danger: #c0392b;
  --code-bg: #131c24;
  --code-ink: #e5eef5;
  --shadow: 0 8px 24px rgba(19, 28, 36, 0.08);
  --radius: 14px;
}

[data-theme="dark"] {
  --bg: #0f161d;
  --surface: #16202a;
  --surface-alt: #1d2a36;
  --ink: #e8f0f2;
  --muted: #9eb1bf;
  --border: #2a3a48;
  --moss: #7ab366;
  --moss-soft: #1d2e20;
  --cyan: #2fd0d6;
  --cyan-soft: #133136;
  --amber: #f2b44c;
  --amber-soft: #332814;
  --code-bg: #0b1016;
  --code-ink: #e6f0f7;
  --shadow: 0 10px 28px rgba(0, 0, 0, 0.35);
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  font-family: "Vazirmatn", "IRANSans", "Segoe UI", Tahoma, sans-serif;
  background: var(--bg);
  color: var(--ink);
  line-height: 1.8;
  font-size: 15.5px;
}

a { color: var(--cyan); text-decoration: none; }
a:hover { text-decoration: underline; }

.topbar {
  position: sticky;
  top: 0;
  z-index: 50;
  background: rgba(22, 32, 42, 0.92);
  backdrop-filter: blur(10px);
  color: #f4f8fa;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.topbar-inner {
  max-width: 1380px;
  margin: 0 auto;
  padding: 0.65rem 1.25rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
}

.brand {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  color: #ffffff;
  font-weight: 800;
  font-size: 1.05rem;
  letter-spacing: -0.01em;
}
.brand:hover { text-decoration: none; }
.brand-gem {
  width: 14px;
  height: 14px;
  border-radius: 3px;
  transform: rotate(45deg);
  background: linear-gradient(135deg, #2fd0d6, #f2b44c);
  display: inline-block;
  box-shadow: 0 0 12px rgba(47, 208, 214, 0.6);
}

.nav-links {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  flex-wrap: wrap;
}
.nav-links a {
  color: #d6e4ec;
  padding: 0.35rem 0.68rem;
  border-radius: 8px;
  font-size: 0.88rem;
  font-weight: 500;
}
.nav-links a:hover, .nav-links a.active {
  background: rgba(47, 208, 214, 0.16);
  color: #ffffff;
  text-decoration: none;
}

.topbar-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.btn, .icon-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--ink);
  padding: 0.42rem 0.85rem;
  border-radius: 9px;
  font-family: inherit;
  font-size: 0.88rem;
  font-weight: 600;
  cursor: pointer;
}
.icon-btn {
  background: rgba(255, 255, 255, 0.08);
  color: #fff;
  border-color: rgba(255, 255, 255, 0.16);
}
.btn-primary {
  background: linear-gradient(135deg, var(--cyan), #0e7c86);
  color: #ffffff;
  border-color: transparent;
}
.btn-primary:hover { text-decoration: none; filter: brightness(1.06); }
.btn-amber {
  background: linear-gradient(135deg, var(--amber), #c47712);
  color: #ffffff;
  border-color: transparent;
}
.btn-amber:hover { text-decoration: none; filter: brightness(1.06); }

/* Hero */
.hero {
  position: relative;
  overflow: hidden;
  border-bottom: 1px solid var(--border);
  background: #131c24;
  color: #f4f8fa;
}
.hero-bg {
  position: absolute;
  inset: 0;
  background-size: cover;
  background-position: center 42%;
  opacity: 0.48;
  filter: saturate(1.08);
}
.hero-scrim {
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, rgba(14, 22, 30, 0.55) 0%, rgba(14, 22, 30, 0.88) 100%);
}
.hero-inner {
  position: relative;
  max-width: 1380px;
  margin: 0 auto;
  padding: 4rem 1.5rem 3.2rem;
}
.hero-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  background: rgba(47, 208, 214, 0.16);
  border: 1px solid rgba(47, 208, 214, 0.4);
  color: #9bf3f6;
  padding: 0.25rem 0.75rem;
  border-radius: 999px;
  font-size: 0.82rem;
  font-weight: 600;
  margin-bottom: 0.9rem;
}
.hero h1 {
  margin: 0 0 0.75rem;
  font-size: clamp(1.9rem, 3.6vw, 2.9rem);
  line-height: 1.3;
  letter-spacing: -0.015em;
}
.hero p.lead {
  max-width: 780px;
  margin: 0 0 1.5rem;
  color: #d6e4ec;
  font-size: 1.05rem;
}
.hero-cta {
  display: flex;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.container {
  max-width: 1380px;
  margin: 0 auto;
  padding: 1.75rem 1.25rem 3.5rem;
}

/* KPI Strip */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
  gap: 0.9rem;
  margin: -2.1rem auto 2rem;
  position: relative;
  z-index: 5;
}
.kpi-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1rem 1.15rem;
  box-shadow: var(--shadow);
}
.kpi-val {
  font-size: 1.75rem;
  font-weight: 800;
  color: var(--cyan);
  line-height: 1.2;
}
.kpi-label {
  font-size: 0.84rem;
  color: var(--muted);
  margin-top: 0.2rem;
}

/* Cards grid */
.section-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 1rem;
  margin: 2rem 0 1rem;
  border-bottom: 1px solid var(--border);
  padding-bottom: 0.45rem;
}
.section-head h2 { margin: 0; font-size: 1.35rem; }
.section-head span { color: var(--muted); font-size: 0.88rem; }

.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
  gap: 1rem;
}
.card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.2rem;
  box-shadow: var(--shadow);
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  transition: transform 0.14s ease, border-color 0.14s ease;
}
.card:hover {
  transform: translateY(-2px);
  border-color: var(--cyan);
}
.card-tag {
  display: inline-block;
  align-self: flex-start;
  font-size: 0.76rem;
  font-weight: 700;
  padding: 0.15rem 0.55rem;
  border-radius: 999px;
  background: var(--moss-soft);
  color: var(--moss);
}
.card h3 { margin: 0.1rem 0; font-size: 1.06rem; }
.card p { margin: 0; color: var(--muted); font-size: 0.9rem; }

/* Doc layout */
.doc-layout {
  display: grid;
  grid-template-columns: 270px minmax(0, 1fr) 230px;
  gap: 1.5rem;
  align-items: start;
}
@media (max-width: 1120px) {
  .doc-layout { grid-template-columns: 240px minmax(0, 1fr); }
  .toc-rail { display: none; }
}
@media (max-width: 820px) {
  .doc-layout { grid-template-columns: minmax(0, 1fr); }
  .sidebar { position: static; max-height: none; }
}

.sidebar, .toc-rail {
  position: sticky;
  top: 4.5rem;
  max-height: calc(100vh - 5.5rem);
  overflow-y: auto;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1rem;
}
.sidebar h4, .toc-rail h4 {
  margin: 0 0 0.65rem;
  font-size: 0.85rem;
  text-transform: uppercase;
  color: var(--muted);
  letter-spacing: 0.03em;
}
.sidebar ul, .toc-rail ul {
  list-style: none;
  margin: 0;
  padding: 0;
}
.sidebar li, .toc-rail li { margin: 0.22rem 0; }
.sidebar a, .toc-rail a {
  display: block;
  padding: 0.28rem 0.55rem;
  border-radius: 7px;
  color: var(--ink);
  font-size: 0.86rem;
}
.sidebar a:hover, .toc-rail a:hover { background: var(--surface-alt); text-decoration: none; }
.sidebar a.current {
  background: var(--cyan-soft);
  color: var(--cyan);
  font-weight: 700;
}
.toc-l3 { padding-right: 0.9rem; font-size: 0.82rem; color: var(--muted); }

.article-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.8rem 2rem;
  box-shadow: var(--shadow);
  min-width: 0;
}
@media (max-width: 640px) {
  .article-card { padding: 1.2rem 1rem; }
}

.breadcrumbs {
  font-size: 0.84rem;
  color: var(--muted);
  margin-bottom: 0.9rem;
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  align-items: center;
}

.doc-toolbar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 0.65rem;
  padding: 0.65rem 0.9rem;
  background: var(--surface-alt);
  border: 1px solid var(--border);
  border-radius: 10px;
  margin-bottom: 1.4rem;
  font-size: 0.85rem;
}

.progress-toggle {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  cursor: pointer;
  font-weight: 600;
}

.prose h1, .prose h2, .prose h3, .prose h4 { line-height: 1.38; margin-top: 1.6rem; }
.prose h1 { margin-top: 0; font-size: 1.85rem; border-bottom: 2px solid var(--border); padding-bottom: 0.5rem; }
.prose h2 { font-size: 1.35rem; border-bottom: 1px solid var(--border); padding-bottom: 0.3rem; }
.prose p { margin: 0.75rem 0; }
.prose code {
  font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Consolas, monospace;
  font-size: 0.86em;
  background: var(--surface-alt);
  padding: 0.12rem 0.38rem;
  border-radius: 5px;
  border: 1px solid var(--border);
}
.code-wrap {
  margin: 1rem 0;
  border-radius: 11px;
  overflow: hidden;
  background: var(--code-bg);
  color: var(--code-ink);
  border: 1px solid #243342;
}
.code-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.35rem 0.8rem;
  background: rgba(255, 255, 255, 0.05);
  font-size: 0.78rem;
  color: #9cb3c5;
}
.copy-btn {
  background: rgba(255, 255, 255, 0.1);
  color: #fff;
  border: none;
  border-radius: 6px;
  padding: 0.18rem 0.55rem;
  cursor: pointer;
  font-size: 0.75rem;
}
.code-wrap pre {
  margin: 0;
  padding: 0.9rem 1rem;
  overflow-x: auto;
  font-family: "JetBrains Mono", ui-monospace, Consolas, monospace;
  font-size: 0.85rem;
  line-height: 1.55;
}
.code-wrap pre code { background: none; border: none; padding: 0; color: inherit; }

.prose blockquote {
  margin: 1rem 0;
  padding: 0.75rem 1.1rem;
  border-right: 4px solid var(--cyan);
  background: var(--cyan-soft);
  border-radius: 0 10px 10px 0;
}

.table-wrap { overflow-x: auto; margin: 1rem 0; }
table { width: 100%; border-collapse: collapse; font-size: 0.9rem; }
th, td {
  border: 1px solid var(--border);
  padding: 0.55rem 0.75rem;
  text-align: right;
  vertical-align: top;
}
th { background: var(--surface-alt); font-weight: 700; }

.prev-next {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 0.8rem;
  margin-top: 2rem;
  padding-top: 1.2rem;
  border-top: 1px solid var(--border);
}
.pn-link {
  background: var(--surface-alt);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 0.8rem 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}
.pn-link small { color: var(--muted); }

/* Filters, badges, graph */
.filter-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 0.65rem;
  margin-bottom: 1.1rem;
}
.filter-bar input, .filter-bar select {
  padding: 0.55rem 0.8rem;
  border: 1px solid var(--border);
  border-radius: 9px;
  background: var(--surface);
  color: var(--ink);
  font-family: inherit;
  font-size: 0.92rem;
  min-width: 190px;
}
.filter-bar input { flex: 1; min-width: 240px; }

.badge {
  display: inline-block;
  padding: 0.14rem 0.52rem;
  border-radius: 999px;
  font-size: 0.76rem;
  font-weight: 700;
}
.b-ok { background: var(--moss-soft); color: var(--moss); }
.b-info { background: var(--cyan-soft); color: var(--cyan); }
.b-warn { background: var(--amber-soft); color: var(--amber); }
.b-block { background: rgba(192, 57, 43, 0.14); color: var(--danger); }

.progress-bar-wrap {
  background: var(--surface-alt);
  border: 1px solid var(--border);
  border-radius: 999px;
  height: 10px;
  overflow: hidden;
  margin-top: 0.45rem;
}
.progress-bar-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--moss), var(--cyan));
  width: 0%;
  transition: width 0.25s ease;
}

#graphCanvas {
  width: 100%;
  height: 460px;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--surface);
  display: block;
}

footer {
  border-top: 1px solid var(--border);
  background: var(--surface);
  color: var(--muted);
  padding: 1.5rem 1.25rem;
  font-size: 0.85rem;
  text-align: center;
}
"""


JS_CONTENT = r"""
(function () {
  const saved = localStorage.getItem("odl_theme");
  if (saved) document.documentElement.setAttribute("data-theme", saved);
  window.toggleTheme = function () {
    const cur = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", cur);
    localStorage.setItem("odl_theme", cur);
  };
  window.copyCode = function (btn) {
    const code = btn.closest(".code-wrap").querySelector("code").innerText;
    navigator.clipboard?.writeText(code).then(() => {
      const old = btn.textContent;
      btn.textContent = "Copied";
      setTimeout(() => (btn.textContent = old), 1400);
    });
  };
  window.getProgressMap = function () {
    try { return JSON.parse(localStorage.getItem("odl_progress_v1") || "{}"); }
    catch { return {}; }
  };
  window.setPageProgress = function (pageId, done) {
    const map = window.getProgressMap();
    if (done) map[pageId] = new Date().toISOString();
    else delete map[pageId];
    localStorage.setItem("odl_progress_v1", JSON.stringify(map));
    window.refreshProgressWidgets();
  };
  window.refreshProgressWidgets = function () {
    const map = window.getProgressMap();
    const cb = document.getElementById("lessonDoneCheckbox");
    if (cb) {
      const pid = cb.getAttribute("data-page-id");
      cb.checked = Boolean(map[pid]);
    }
    document.querySelectorAll("[data-progress-group]").forEach((el) => {
      const ids = (el.getAttribute("data-progress-ids") || "").split(",").filter(Boolean);
      const doneCount = ids.filter((id) => map[id]).length;
      const pct = ids.length ? Math.round((doneCount / ids.length) * 100) : 0;
      const fill = el.querySelector(".progress-bar-fill");
      const txt = el.querySelector(".progress-text");
      if (fill) fill.style.width = pct + "%";
      if (txt) txt.textContent = `${doneCount} از ${ids.length} (${pct}٪) — ذخیره محلی در مرورگر`;
    });
  };
  document.addEventListener("DOMContentLoaded", window.refreshProgressWidgets);
})();
"""


def page_shell(
    title: str,
    body_html: str,
    root_rel: str,
    active_nav: str,
    repo_url: str,
    extra_head: str = "",
    extra_scripts: str = "",
) -> str:
    nav_items = [
        ("home", "خانه", f"{root_rel}index.html"),
        ("universal", "برنامه جامع (U01–U24)", f"{root_rel}section-universal.html"),
        ("applied", "مسیر Overgrowth (C01–C12)", f"{root_rel}section-applied.html"),
        ("graph", "گراف دانش", f"{root_rel}graph.html"),
        ("resources", "کتابخانه منابع", f"{root_rel}resources.html"),
        ("status", "ممیزی و وضعیت", f"{root_rel}status.html"),
        ("search", "جستجو", f"{root_rel}search.html"),
    ]
    nav_html = "".join(
        f'<a href="{href}" class="{"active" if key == active_nav else ""}">{label}</a>'
        for key, label, href in nav_items
    )
    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(title)} — Overgrowth Development Lab</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Vazirmatn:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css" />
  <link rel="stylesheet" href="{root_rel}assets/portal.css" />
  {extra_head}
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <a class="brand" href="{root_rel}index.html">
        <span class="brand-gem" aria-hidden="true"></span>
        <span>Overgrowth Development Lab</span>
      </a>
      <nav class="nav-links" aria-label="ناوبری اصلی">{nav_html}</nav>
      <div class="topbar-actions">
        <button class="icon-btn" type="button" onclick="toggleTheme()" title="تغییر تم روشن/تاریک">تم</button>
        <a class="icon-btn" href="{html.escape(repo_url)}" target="_blank" rel="noopener noreferrer">GitHub</a>
      </div>
    </div>
  </header>
  {body_html}
  <footer>
    <div>Overgrowth Development Lab — Knowledge Portal · تولید خودکار از فایل‌های مرجع مخزن بدون تکرار دستی</div>
    <div style="margin-top:0.3rem;">پیگیری پیشرفت مطالعه فقط به‌صورت محلی در مرورگر شما (<code>localStorage</code>) ذخیره می‌شود و هیچ سرور یا حساب کاربری خارجی ندارد.</div>
  </footer>
  <script src="{root_rel}assets/portal.js"></script>
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"
    onload="renderMathInElement(document.body, {{delimiters:[{{left:'$$',right:'$$',display:true}},{{left:'$',right:'$',display:false}}]}});"></script>
  <script type="module">
    import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
    mermaid.initialize({{ startOnLoad: true, theme: document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'neutral' }});
  </script>
  {extra_scripts}
</body>
</html>
"""


def build_portal(repo_root: Path, out_dir: Path, repo_url: str) -> dict[str, Any]:
    git_sha = get_git_sha(repo_root)
    git_branch = get_git_branch(repo_root)

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    assets_dir = out_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    # Write CSS, JS, and .nojekyll
    (assets_dir / "portal.css").write_text(CSS_CONTENT.strip() + "\n", encoding="utf-8")
    (assets_dir / "portal.js").write_text(JS_CONTENT.strip() + "\n", encoding="utf-8")
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")

    # Copy hero artwork if present
    hero_candidates = [
        repo_root / "assets" / "portal" / "hero-island.png",
        repo_root / "assets" / "hero-island.png",
    ]
    hero_present = False
    for cand in hero_candidates:
        if cand.exists():
            shutil.copy2(cand, assets_dir / "hero-island.png")
            hero_present = True
            break

    # Discover all markdown files
    md_files: list[str] = []
    for dirpath, dirnames, filenames in os.walk(repo_root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        for fname in sorted(filenames):
            if fname.lower().endswith(".md"):
                full = Path(dirpath) / fname
                rel = full.relative_to(repo_root).as_posix()
                md_files.append(rel)

    md_to_out = {rel: make_output_html_path(rel) for rel in md_files}

    # Parse metadata & group by section
    docs: list[dict[str, Any]] = []
    by_section: dict[str, list[dict[str, Any]]] = defaultdict(list)
    search_index: list[dict[str, Any]] = []

    for rel in md_files:
        raw = (repo_root / rel).read_text(encoding="utf-8", errors="replace")
        meta, body = strip_frontmatter(raw)
        title = extract_title(rel, meta, body)
        sec = classify_section(rel)
        out_rel = md_to_out[rel]
        plain = re.sub(r"```[\s\S]*?```", " ", body)
        plain = re.sub(r"[#*_`>\[\]\(\)|]", " ", plain)
        plain = re.sub(r"\s+", " ", plain).strip()
        snippet = plain[:240]
        doc = {
            "src": rel,
            "out": out_rel,
            "section": sec,
            "title": title,
            "meta": meta,
            "body": body,
            "snippet": snippet,
            "is_lesson": ("/modules/" in rel or "/universal/" in rel) and not rel.endswith("README.md"),
        }
        docs.append(doc)
        by_section[sec].append(doc)
        search_index.append(
            {
                "title": title,
                "src": rel,
                "url": out_rel,
                "section": sec,
                "section_fa": SECTION_META[sec]["fa"],
                "snippet": snippet,
            }
        )

    # Render each markdown document
    for sec, sec_docs in by_section.items():
        for idx, doc in enumerate(sec_docs):
            out_path = out_dir / doc["out"]
            out_path.parent.mkdir(parents=True, exist_ok=True)
            root_rel = posixpath.relpath(".", posixpath.dirname(doc["out"]))
            root_rel = "" if root_rel == "." else root_rel + "/"

            html_body, toc = markdown_to_html(
                doc["body"], doc["src"], doc["out"], md_to_out, repo_url, git_sha
            )

            # Sidebar list (capped around current neighborhood if huge, or full up to 160)
            sidebar_items = []
            for sdoc in sec_docs[:180]:
                href = rel_href(doc["out"], sdoc["out"])
                cls = "current" if sdoc["src"] == doc["src"] else ""
                sidebar_items.append(f'<li><a class="{cls}" href="{html.escape(href)}">{html.escape(sdoc["title"])}</a></li>')
            if len(sec_docs) > 180:
                sidebar_items.append(
                    f'<li><a href="{root_rel}section-{sec}.html">مشاهده همه {len(sec_docs)} صفحه...</a></li>'
                )

            toc_html = "".join(
                f'<li class="{"toc-l3" if lvl == 3 else ""}"><a href="#{html.escape(slug)}">{html.escape(lbl)}</a></li>'
                for lvl, slug, lbl in toc[:40]
            ) or '<li style="color:var(--muted);font-size:0.82rem;">بدون زیرعنوان</li>'

            prev_html = ""
            if idx > 0:
                pdoc = sec_docs[idx - 1]
                prev_html = (
                    f'<a class="pn-link" href="{html.escape(rel_href(doc["out"], pdoc["out"]))}">'
                    f'<small>← صفحه قبلی</small><strong>{html.escape(pdoc["title"])}</strong></a>'
                )
            next_html = ""
            if idx + 1 < len(sec_docs):
                ndoc = sec_docs[idx + 1]
                next_html = (
                    f'<a class="pn-link" href="{html.escape(rel_href(doc["out"], ndoc["out"]))}">'
                    f'<small>صفحه بعدی →</small><strong>{html.escape(ndoc["title"])}</strong></a>'
                )

            gh_src_url = f"{repo_url}/blob/{git_sha}/{quote(doc['src'])}"
            page_content = f"""
            <main class="container">
              <div class="doc-layout">
                <aside class="sidebar">
                  <h4>{html.escape(SECTION_META[sec]["fa"])}</h4>
                  <ul>{"".join(sidebar_items)}</ul>
                </aside>
                <article class="article-card">
                  <div class="breadcrumbs">
                    <a href="{root_rel}index.html">خانه</a> <span>/</span>
                    <a href="{root_rel}section-{sec}.html">{html.escape(SECTION_META[sec]["fa"])}</a> <span>/</span>
                    <span dir="ltr">{html.escape(doc["src"])}</span>
                  </div>
                  <div class="doc-toolbar">
                    <label class="progress-toggle">
                      <input id="lessonDoneCheckbox" type="checkbox" data-page-id="{html.escape(doc['src'])}"
                        onchange="setPageProgress('{html.escape(doc['src'])}', this.checked)" />
                      <span>علامت‌گذاری به‌عنوان مطالعه‌شده (ذخیره محلی)</span>
                    </label>
                    <a href="{html.escape(gh_src_url)}" target="_blank" rel="noopener noreferrer" dir="ltr">Source @ {html.escape(git_sha)} ↗</a>
                  </div>
                  <div class="prose">{html_body}</div>
                  <div class="prev-next">{prev_html}{next_html}</div>
                </article>
                <aside class="toc-rail">
                  <h4>فهرست همین صفحه</h4>
                  <ul>{toc_html}</ul>
                </aside>
              </div>
            </main>
            """
            active_nav = sec if sec in {"universal", "applied"} else "home"
            out_path.write_text(
                page_shell(doc["title"], page_content, root_rel, active_nav, repo_url),
                encoding="utf-8",
            )

    # Load structured data for interactive explorers
    nodes = load_jsonl(repo_root / "knowledge" / "nodes.jsonl")
    edges = load_jsonl(repo_root / "knowledge" / "edges.jsonl")
    resources = load_jsonl(repo_root / "research" / "combined-catalog.jsonl")
    if not resources:
        resources = load_jsonl(repo_root / "research" / "source-catalog.jsonl")
    tasks_raw = load_json(repo_root / "workspace" / "TASKS.json")
    scorecard = load_json(repo_root / "audit" / "QUALITY-SCORECARD.json")
    traceability = load_csv(repo_root / "audit" / "REQUIREMENTS-TRACEABILITY.csv")

    # Normalize tasks list
    tasks_list: list[dict[str, Any]] = []
    if isinstance(tasks_raw, list):
        tasks_list = tasks_raw
    elif isinstance(tasks_raw, dict):
        tasks_list = tasks_raw.get("tasks", []) or list(tasks_raw.values())
        tasks_list = [t for t in tasks_list if isinstance(t, dict)]

    # Export JSON data files
    (out_dir / "search-index.json").write_text(
        json.dumps(search_index, ensure_ascii=False), encoding="utf-8"
    )
    (out_dir / "graph-data.json").write_text(
        json.dumps({"nodes": nodes[:800], "edges": edges[:1600], "total_nodes": len(nodes), "total_edges": len(edges)}, ensure_ascii=False),
        encoding="utf-8",
    )
    (out_dir / "resources-data.json").write_text(
        json.dumps(resources, ensure_ascii=False), encoding="utf-8"
    )

    # Section index pages
    for sec, fa_name, en_name, desc in SECTIONS:
        sec_docs = by_section.get(sec, [])
        ids_csv = ",".join(d["src"] for d in sec_docs)
        cards = []
        for d in sec_docs:
            cards.append(
                f'<a class="card" href="{html.escape(d["out"])}">'
                f'<span class="card-tag" dir="ltr">{html.escape(Path(d["src"]).parent.as_posix() or "root")}</span>'
                f'<h3>{html.escape(d["title"])}</h3>'
                f'<p>{html.escape(d["snippet"][:135])}...</p>'
                f'</a>'
            )
        sec_body = f"""
        <main class="container">
          <div class="section-head">
            <h2>{html.escape(fa_name)}</h2>
            <span dir="ltr">{html.escape(en_name)} · {len(sec_docs)} pages</span>
          </div>
          <p style="color:var(--muted);margin-top:0;">{html.escape(desc)}</p>
          <div class="card" style="margin-bottom:1.25rem;" data-progress-group="{sec}" data-progress-ids="{html.escape(ids_csv)}">
            <strong>پیشرفت مطالعه این بخش</strong>
            <div class="progress-text" style="font-size:0.86rem;color:var(--muted);"></div>
            <div class="progress-bar-wrap"><div class="progress-bar-fill"></div></div>
          </div>
          <div class="card-grid">{"".join(cards) or '<p>صفحه‌ای در این بخش یافت نشد.</p>'}</div>
        </main>
        """
        (out_dir / f"section-{sec}.html").write_text(
            page_shell(fa_name, sec_body, "", sec if sec in {"universal", "applied"} else "home", repo_url),
            encoding="utf-8",
        )

    # Search page
    search_body = """
    <main class="container">
      <div class="section-head">
        <h2>جستجوی تمام‌متن در پورتال دانش</h2>
        <span>Full-Text Search</span>
      </div>
      <div class="filter-bar">
        <input id="qInput" type="search" placeholder="جستجو در عنوان درس‌ها، مفاهیم، C01، U05، AngelScript، Physics..." autofocus />
        <select id="secFilter">
          <option value="">همه بخش‌ها</option>
          <option value="universal">برنامه درسی جامع (U01–U24)</option>
          <option value="applied">مسیر کاربردی Overgrowth (C01–C12)</option>
          <option value="design">طراحی بازی و جهان‌سازی</option>
          <option value="engineering">معماری و مهندسی موتور</option>
          <option value="labs">آزمایشگاه‌ها و Manim</option>
          <option value="research">پژوهش و یادداشت‌ها</option>
          <option value="audit">ممیزی و اعتبارسنجی</option>
          <option value="reports">گزارش‌ها و وضعیت پروژه</option>
        </select>
      </div>
      <div id="searchMeta" style="color:var(--muted);margin-bottom:0.9rem;font-size:0.9rem;"></div>
      <div id="searchResults" class="card-grid"></div>
    </main>
    """
    search_script = """
    <script>
    (async function(){
      const data = await fetch('search-index.json').then(r => r.json());
      const qEl = document.getElementById('qInput');
      const sEl = document.getElementById('secFilter');
      const resEl = document.getElementById('searchResults');
      const metaEl = document.getElementById('searchMeta');
      function render(){
        const q = qEl.value.trim().toLowerCase();
        const sec = sEl.value;
        const hits = data.filter(item => {
          if (sec && item.section !== sec) return false;
          if (!q) return true;
          return (item.title + ' ' + item.src + ' ' + item.snippet).toLowerCase().includes(q);
        });
        metaEl.textContent = `${hits.length} نتیجه از ${data.length} سند`;
        resEl.innerHTML = hits.slice(0, 80).map(item => `
          <a class="card" href="${item.url}">
            <span class="card-tag">${item.section_fa}</span>
            <h3>${item.title}</h3>
            <p>${item.snippet.slice(0, 150)}...</p>
            <small dir="ltr" style="color:var(--muted);margin-top:auto;">${item.src}</small>
          </a>
        `).join('');
      }
      qEl.addEventListener('input', render);
      sEl.addEventListener('change', render);
      render();
    })();
    </script>
    """
    (out_dir / "search.html").write_text(
        page_shell("جستجو", search_body, "", "search", repo_url, extra_scripts=search_script),
        encoding="utf-8",
    )

    # Interactive Knowledge Graph page
    graph_body = f"""
    <main class="container">
      <div class="section-head">
        <h2>کاوشگر گراف دانش مشترک</h2>
        <span dir="ltr">{len(nodes)} Nodes · {len(edges)} Edges</span>
      </div>
      <p style="color:var(--muted);margin-top:0;">نمای تعاملی گره‌ها و روابط میان برنامه درسی جامع، مسیر کاربردی Overgrowth، موتور Phoenix و منابع پژوهشی (تولید مستقیم از <code>knowledge/nodes.jsonl</code> و <code>edges.jsonl</code>).</p>
      <div class="filter-bar">
        <input id="gSearch" type="search" placeholder="فیلتر گره‌ها بر اساس شناسه، عنوان یا نوع..." />
        <select id="gType"><option value="">همه انواع گره</option></select>
      </div>
      <canvas id="graphCanvas" width="1100" height="460"></canvas>
      <div class="table-wrap" style="margin-top:1.25rem;">
        <table>
          <thead><tr><th>شناسه</th><th>نوع</th><th>عنوان / برچسب</th><th>جزئیات</th></tr></thead>
          <tbody id="gTableBody"></tbody>
        </table>
      </div>
    </main>
    """
    graph_script = """
    <script>
    (async function(){
      const data = await fetch('graph-data.json').then(r => r.json());
      const nodes = data.nodes || [];
      const edges = data.edges || [];
      const types = [...new Set(nodes.map(n => n.type || n.entity_type || 'concept'))].sort();
      const sel = document.getElementById('gType');
      types.forEach(t => { const o = document.createElement('option'); o.value = t; o.textContent = t; sel.appendChild(o); });
      const canvas = document.getElementById('graphCanvas');
      const ctx = canvas.getContext('2d');
      const colors = ['#119da4', '#48733d', '#d98c1f', '#6c5ce7', '#e17055', '#0984e3', '#00b894'];
      const typeColor = t => colors[Math.abs(types.indexOf(t)) % colors.length];

      function draw(filtered){
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        const sample = filtered.slice(0, 140);
        const pos = {};
        const cx = canvas.width / 2, cy = canvas.height / 2;
        sample.forEach((n, idx) => {
          const angle = (idx / Math.max(sample.length, 1)) * Math.PI * 2;
          const ring = 95 + (idx % 4) * 44;
          const x = cx + Math.cos(angle) * ring * 1.9;
          const y = cy + Math.sin(angle) * ring * 0.92;
          pos[n.id] = { x, y, n };
        });
        ctx.strokeStyle = 'rgba(130, 155, 175, 0.24)';
        ctx.lineWidth = 1;
        edges.forEach(e => {
          const a = pos[e.source || e.from], b = pos[e.target || e.to];
          if (a && b) { ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke(); }
        });
        Object.values(pos).forEach(({x, y, n}) => {
          const t = n.type || n.entity_type || 'concept';
          ctx.fillStyle = typeColor(t);
          ctx.beginPath(); ctx.arc(x, y, 5.2, 0, Math.PI * 2); ctx.fill();
        });
      }

      function render(){
        const q = document.getElementById('gSearch').value.trim().toLowerCase();
        const t = sel.value;
        const filtered = nodes.filter(n => {
          const nt = n.type || n.entity_type || 'concept';
          if (t && nt !== t) return false;
          if (!q) return true;
          return JSON.stringify(n).toLowerCase().includes(q);
        });
        draw(filtered);
        document.getElementById('gTableBody').innerHTML = filtered.slice(0, 100).map(n => `
          <tr>
            <td dir="ltr"><code>${n.id || ''}</code></td>
            <td><span class="badge b-info">${n.type || n.entity_type || 'node'}</span></td>
            <td>${n.label || n.title || n.name || ''}</td>
            <td style="color:var(--muted);font-size:0.84rem;">${(n.summary || n.description || '').slice(0, 120)}</td>
          </tr>
        `).join('');
      }
      document.getElementById('gSearch').addEventListener('input', render);
      sel.addEventListener('change', render);
      render();
    })();
    </script>
    """
    (out_dir / "graph.html").write_text(
        page_shell("گراف دانش", graph_body, "", "graph", repo_url, extra_scripts=graph_script),
        encoding="utf-8",
    )

    # Resource Library page
    res_body = f"""
    <main class="container">
      <div class="section-head">
        <h2>کتابخانه منابع پژوهشی و آموزشی</h2>
        <span dir="ltr">{len(resources)} Curated Resources</span>
      </div>
      <div class="filter-bar">
        <input id="rSearch" type="search" placeholder="جستجو در عنوان کتاب، مقاله، نویسنده، ماژول یا لینک..." />
        <select id="rType"><option value="">همه انواع منبع</option></select>
        <select id="rStatus"><option value="">همه وضعیت‌های راستی‌آزمایی</option></select>
      </div>
      <div id="rCount" style="color:var(--muted);margin-bottom:0.8rem;font-size:0.9rem;"></div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>شناسه</th><th>عنوان و نویسنده</th><th>نوع</th><th>وضعیت</th><th>لینک مرجع</th></tr></thead>
          <tbody id="rBody"></tbody>
        </table>
      </div>
    </main>
    """
    res_script = """
    <script>
    (async function(){
      const items = await fetch('resources-data.json').then(r => r.json());
      const types = [...new Set(items.map(x => x.resource_type || x.type || 'resource'))].sort();
      const stats = [...new Set(items.map(x => x.verification_status || x.access_status || 'unknown'))].sort();
      const tSel = document.getElementById('rType');
      const sSel = document.getElementById('rStatus');
      types.forEach(v => { const o = document.createElement('option'); o.value = v; o.textContent = v; tSel.appendChild(o); });
      stats.forEach(v => { const o = document.createElement('option'); o.value = v; o.textContent = v; sSel.appendChild(o); });
      function render(){
        const q = document.getElementById('rSearch').value.trim().toLowerCase();
        const t = tSel.value, s = sSel.value;
        const rows = items.filter(x => {
          if (t && (x.resource_type || x.type || 'resource') !== t) return false;
          if (s && (x.verification_status || x.access_status || 'unknown') !== s) return false;
          if (!q) return true;
          return JSON.stringify(x).toLowerCase().includes(q);
        });
        document.getElementById('rCount').textContent = `نمایش ${Math.min(rows.length, 150)} از ${rows.length} منبع مطابق`;
        document.getElementById('rBody').innerHTML = rows.slice(0, 150).map(x => {
          const url = x.canonical_url || x.access_url || x.url || '';
          const link = url ? `<a href="${url}" target="_blank" rel="noopener noreferrer">مشاهده ↗</a>` : '—';
          return `<tr>
            <td dir="ltr"><code>${x.id || ''}</code></td>
            <td><strong>${x.title || ''}</strong><div style="color:var(--muted);font-size:0.83rem;">${x.authors || x.author || ''} ${x.publication_year ? '('+x.publication_year+')' : ''}</div></td>
            <td><span class="badge b-info">${x.resource_type || x.type || ''}</span></td>
            <td><span class="badge b-ok">${x.verification_status || x.access_status || ''}</span></td>
            <td>${link}</td>
          </tr>`;
        }).join('');
      }
      document.getElementById('rSearch').addEventListener('input', render);
      tSel.addEventListener('change', render);
      sSel.addEventListener('change', render);
      render();
    })();
    </script>
    """
    (out_dir / "resources.html").write_text(
        page_shell("کتابخانه منابع", res_body, "", "resources", repo_url, extra_scripts=res_script),
        encoding="utf-8",
    )

    # Audit & Project Status page
    task_rows = []
    for t in tasks_list:
        st = str(t.get("status", "unknown"))
        bcls = "b-ok" if "verified" in st or st == "completed" else ("b-block" if st == "blocked" else "b-warn")
        task_rows.append(
            f'<tr><td dir="ltr"><code>{html.escape(str(t.get("id", "")))}</code></td>'
            f'<td>{html.escape(str(t.get("epic", "")))}</td>'
            f'<td>{html.escape(str(t.get("description", "")))}</td>'
            f'<td><span class="badge {bcls}">{html.escape(st)}</span></td>'
            f'<td style="font-size:0.84rem;color:var(--muted);">{html.escape(str(t.get("next_action", "")))}</td></tr>'
        )
    trace_rows = []
    for row in traceability[:80]:
        vals = list(row.values())
        cells = "".join(f"<td>{html.escape(str(v))}</td>" for v in vals[:6])
        trace_rows.append(f"<tr>{cells}</tr>")
    trace_headers = "".join(f"<th>{html.escape(k)}</th>" for k in (list(traceability[0].keys())[:6] if traceability else []))
    scorecard_pre = html.escape(json.dumps(scorecard, ensure_ascii=False, indent=2)) if scorecard else "{}"

    status_body = f"""
    <main class="container">
      <div class="section-head">
        <h2>داشبورد ممیزی، ردیابی و وضعیت کارها</h2>
        <span dir="ltr">Branch: {html.escape(git_branch)} @ {html.escape(git_sha)}</span>
      </div>
      <div class="card-grid" style="margin-bottom:1.5rem;">
        <a class="card" href="section-audit.html"><span class="card-tag">Audit</span><h3>گزارش‌های ممیزی فاز ۲</h3><p>مشاهده AUDIT-REPORT، اقدامات اصلاحی و موانع باقی‌مانده</p></a>
        <a class="card" href="section-reports.html"><span class="card-tag">Reports</span><h3>گزارش‌های پیشرفت و تست بومی</h3><p>مشاهده PROGRESS، VALIDATION و چک‌لیست NATIVE-SMOKE</p></a>
      </div>
      <h3>فهرست کارهای پروژه (<code>workspace/TASKS.json</code>)</h3>
      <div class="table-wrap">
        <table>
          <thead><tr><th>شناسه</th><th>بخش</th><th>شرح تسک</th><th>وضعیت</th><th>اقدام بعدی</th></tr></thead>
          <tbody>{"".join(task_rows) or '<tr><td colspan="5">داده‌ای یافت نشد.</td></tr>'}</tbody>
        </table>
      </div>
      <h3>ماتریس ردیابی نیازمندی‌ها (<code>audit/REQUIREMENTS-TRACEABILITY.csv</code>)</h3>
      <div class="table-wrap">
        <table>
          <thead><tr>{trace_headers or '<th>Requirement</th>'}</tr></thead>
          <tbody>{"".join(trace_rows) or '<tr><td>داده‌ای یافت نشد.</td></tr>'}</tbody>
        </table>
      </div>
      <h3>کارت امتیاز کیفیت (<code>audit/QUALITY-SCORECARD.json</code>)</h3>
      <div class="code-wrap" dir="ltr"><pre><code>{scorecard_pre}</code></pre></div>
    </main>
    """
    (out_dir / "status.html").write_text(
        page_shell("ممیزی و وضعیت", status_body, "", "status", repo_url),
        encoding="utf-8",
    )

    # Home Page (index.html)
    applied_lessons = [d for d in by_section.get("applied", []) if d["is_lesson"]]
    universal_lessons = [d for d in by_section.get("universal", []) if d["is_lesson"]]
    hero_style = (
        'style="background-image:url(\'assets/hero-island.png\');"'
        if hero_present
        else 'style="background: radial-gradient(circle at 78% 28%, rgba(242,180,76,0.35), transparent 45%), linear-gradient(135deg, #12212c, #1f3c3a, #243442);"'
    )
    start_href = md_to_out.get("START-HERE.md", "section-start.html")
    section_cards = "".join(
        f'<a class="card" href="section-{sec}.html">'
        f'<span class="card-tag" dir="ltr">{html.escape(en_name)} · {len(by_section.get(sec, []))}</span>'
        f'<h3>{html.escape(fa_name)}</h3>'
        f'<p>{html.escape(desc)}</p>'
        f'</a>'
        for sec, fa_name, en_name, desc in SECTIONS
    )

    home_body = f"""
    <section class="hero">
      <div class="hero-bg" {hero_style}></div>
      <div class="hero-scrim"></div>
      <div class="hero-inner">
        <span class="hero-badge">White Rim · Phoenix Engine · Universal Game Dev Mastery</span>
        <h1>آزمایشگاه توسعه و پورتال دانش Overgrowth</h1>
        <p class="lead">
          پورتال مستندات، برنامه درسی جامع (۲۴ حوزه مستقل از موتور)، مسیر کاربردی مادسازی و تبدیل کامل Overgrowth (۱۰۱ درس)،
          گراف دانش یکپارچه، کتابخانه منابع و گزارش‌های ممیزی — تولیدشده مستقیماً از فایل‌های مرجع مخزن.
        </p>
        <div class="hero-cta">
          <a class="btn btn-primary" href="{html.escape(start_href)}">شروع از اینجا (Start Here)</a>
          <a class="btn btn-amber" href="section-universal.html">برنامه درسی جامع (U01–U24)</a>
          <a class="btn" href="section-applied.html">مسیر کاربردی Overgrowth (C01–C12)</a>
          <a class="btn" href="graph.html">کاوشگر گراف دانش</a>
        </div>
      </div>
    </section>
    <main class="container">
      <section class="kpi-grid" aria-label="آمار مخزن">
        <div class="kpi-card"><div class="kpi-val">{len(docs)}</div><div class="kpi-label">کل صفحات مستندات و درس‌ها</div></div>
        <div class="kpi-card"><div class="kpi-val">{len(universal_lessons)}</div><div class="kpi-label">درس‌های مسیر جامع (U01–U24)</div></div>
        <div class="kpi-card"><div class="kpi-val">{len(applied_lessons)}</div><div class="kpi-label">درس‌های مسیر کاربردی (C01–C12)</div></div>
        <div class="kpi-card"><div class="kpi-val">{len(nodes)}</div><div class="kpi-label">گره‌های گراف دانش</div></div>
        <div class="kpi-card"><div class="kpi-val">{len(resources)}</div><div class="kpi-label">منابع پژوهشی ثبت‌شده</div></div>
      </section>
      <div class="section-head">
        <h2>بخش‌های اصلی پورتال</h2>
        <span dir="ltr">Canonical Repository Build @ {html.escape(git_sha)}</span>
      </div>
      <div class="card-grid">{section_cards}</div>
    </main>
    """
    (out_dir / "index.html").write_text(
        page_shell("خانه", home_body, "", "home", repo_url),
        encoding="utf-8",
    )

    summary = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "git_branch": git_branch,
        "git_sha": git_sha,
        "hero_artwork_included": hero_present,
        "total_markdown_pages": len(docs),
        "universal_lessons": len(universal_lessons),
        "applied_lessons": len(applied_lessons),
        "graph_nodes": len(nodes),
        "graph_edges": len(edges),
        "resources": len(resources),
        "tasks": len(tasks_list),
        "traceability_rows": len(traceability),
    }
    (out_dir / "portal-manifest.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return summary


def validate_portal(out_dir: Path) -> dict[str, Any]:
    html_files = sorted(out_dir.rglob("*.html"))
    broken_links: list[dict[str, str]] = []
    missing_rtl: list[str] = []

    href_re = re.compile(r'href="([^"]+)"')
    for hf in html_files:
        text = hf.read_text(encoding="utf-8")
        rel_hf = hf.relative_to(out_dir).as_posix()
        if 'dir="rtl"' not in text or 'lang="fa"' not in text:
            missing_rtl.append(rel_hf)
        no_script = re.sub(r"<script\b[^>]*>[\s\S]*?</script>", "", text)
        for m in href_re.finditer(no_script):
            target = m.group(1)
            if target.startswith(("http://", "https://", "mailto:", "#", "javascript:")):
                continue
            clean = target.split("#", 1)[0].split("?", 1)[0]
            if not clean:
                continue
            resolved = (hf.parent / clean).resolve()
            if not resolved.exists():
                broken_links.append({"from": rel_hf, "href": target})

    json_checks = {}
    for jf in ["search-index.json", "graph-data.json", "resources-data.json", "portal-manifest.json"]:
        p = out_dir / jf
        ok = False
        if p.exists():
            try:
                json.loads(p.read_text(encoding="utf-8"))
                ok = True
            except Exception:
                ok = False
        json_checks[jf] = ok

    report = {
        "html_page_count": len(html_files),
        "broken_internal_links_count": len(broken_links),
        "broken_internal_links_sample": broken_links[:25],
        "missing_rtl_count": len(missing_rtl),
        "json_artifacts_valid": json_checks,
        "passed": len(html_files) >= 6 and len(broken_links) == 0 and len(missing_rtl) == 0 and all(json_checks.values()),
    }
    (out_dir / "portal-validation.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Overgrowth Development Lab Knowledge Portal")
    parser.add_argument("--root", default=".", help="Repository root directory")
    parser.add_argument("--out", default="dist/portal", help="Output directory for static site")
    parser.add_argument("--repo-url", default=REPO_URL_DEFAULT, help="Canonical GitHub repository URL")
    parser.add_argument("--validate", action="store_true", help="Run post-build link & artifact validation")
    args = parser.parse_args()

    repo_root = Path(args.root).resolve()
    out_dir = Path(args.out).resolve()
    summary = build_portal(repo_root, out_dir, args.repo_url)
    print(json.dumps({"build_summary": summary}, ensure_ascii=False, indent=2))

    if args.validate:
        report = validate_portal(out_dir)
        print(json.dumps({"validation": report}, ensure_ascii=False, indent=2))
        if not report["passed"]:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
