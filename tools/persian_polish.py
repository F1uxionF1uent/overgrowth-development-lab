#!/usr/bin/env python3
"""
Persian Writing & Orthography Audit + Safe Cleanup Pipeline
Inspired by ali2000hos/persian-writing (https://github.com/ali2000hos/persian-writing).
- Normalizes Arabic ي/ك to Persian ی/ک outside code/math/URLs/frontmatter.
- Fixes common Persian ZWNJ (نیم‌فاصله) patterns (می‌، نمی‌، ها، تر، ترین).
- Flags Persian AI-tell clichés for human-reading editorial review.
"""
from __future__ import annotations
import argparse, json, os, re
from pathlib import Path

SKIP_DIRS = {".git", ".github", ".obsidian", "node_modules", "__pycache__", "dist", "_site", "site", "upstream", "portal-astro", "wikijs"}

AI_TELLS = [
    "در دنیای امروز",
    "لازم به ذکر است",
    "شایان ذکر است",
    "قابل توجه است که",
    "به عبارت دیگر",
    "در نتیجه می‌توان گفت",
    "نقش بسزایی ایفا می‌کند",
    "به طور کلی می‌توان بیان کرد",
    "در این راستا",
    "از اهمیت ویژه‌ای برخوردار است",
]

ZWNJ = "\u200c"

def clean_persian_line(line: str) -> str:
    # Protect inline code, math $...$, and markdown links/URLs
    tokens: list[str] = []
    def _hold(m: re.Match[str]) -> str:
        tokens.append(m.group(0))
        return f"\x00T{len(tokens)-1}\x00"

    s = re.sub(r"`[^`]+`|\$[^$]+\$|https?://\S+|\]\([^)]+\)", _hold, line)
    # Arabic to Persian letters
    s = s.replace("\u064a", "\u06cc").replace("\u0643", "\u06a9").replace("\u0629", "\u0647")
    # Common ZWNJ fixes for می / نمی before Persian verbs
    s = re.sub(r"(?<!\S)(ن?می)\s+([\u0600-\u06FF]{2,})", rf"\1{ZWNJ}\2", s)
    # Plural ها / های / هایی / هاست
    s = re.sub(r"([\u0600-\u06FF]{2,})\s+(ها(?:ی|یی|یش|یم|یت|یمان|یتان|یشان|ست)?)(?=[\s،؛.!؟:»)]|$)", rf"\1{ZWNJ}\2", s)
    # Comparative تر / ترین
    s = re.sub(r"([\u0600-\u06FF]{2,})\s+(ترین|تر)(?=[\s،؛.!؟:»)]|$)", rf"\1{ZWNJ}\2", s)
    # Collapse multiple spaces (not leading indentation)
    m_indent = re.match(r"^(\s*)(.*)$", s)
    if m_indent:
        s = m_indent.group(1) + re.sub(r" {2,}", " ", m_indent.group(2))
    for i, tok in enumerate(tokens):
        s = s.replace(f"\x00T{i}\x00", tok)
    return s

def process_markdown(text: str) -> tuple[str, dict]:
    lines = text.splitlines()
    out_lines: list[str] = []
    in_code = False
    in_fm = False
    fm_done = False
    zwnj_changes = 0
    arabic_fixes = 0
    ai_hits: list[str] = []

    for idx, line in enumerate(lines):
        st = line.strip()
        if idx == 0 and st == "---":
            in_fm = True
            out_lines.append(line)
            continue
        if in_fm:
            out_lines.append(line)
            if st == "---":
                in_fm = False
                fm_done = True
            continue
        if st.startswith("```"):
            in_code = not in_code
            out_lines.append(line)
            continue
        if in_code:
            out_lines.append(line)
            continue

        for phrase in AI_TELLS:
            if phrase in line:
                ai_hits.append(phrase)

        cleaned = clean_persian_line(line)
        if cleaned != line:
            if ("\u064a" in line or "\u0643" in line) and ("\u064a" not in cleaned and "\u0643" not in cleaned):
                arabic_fixes += 1
            if cleaned.count(ZWNJ) > line.count(ZWNJ):
                zwnj_changes += cleaned.count(ZWNJ) - line.count(ZWNJ)
        out_lines.append(cleaned)

    new_text = "\n".join(out_lines) + ("\n" if text.endswith("\n") else "")
    stats = {
        "changed": new_text != text,
        "zwnj_added": zwnj_changes,
        "arabic_lines_fixed": arabic_fixes,
        "ai_tell_hits": sorted(set(ai_hits)),
    }
    return new_text, stats

def main() -> int:
    ap = argparse.ArgumentParser(description="Audit and polish Persian Markdown files")
    ap.add_argument("--root", default=".", help="Repository root")
    ap.add_argument("--apply", action="store_true", help="Write orthography fixes back to Markdown files")
    ap.add_argument("--report", default="reports/persian-writing-audit.json", help="Output JSON audit report")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    files_scanned = 0
    files_changed = 0
    total_zwnj = 0
    total_arabic = 0
    flagged_ai: list[dict] = []

    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d not in SKIP_DIRS and not d.startswith("."))
        for f in sorted(fns):
            if not f.lower().endswith(".md"):
                continue
            p = Path(dp) / f
            rel = p.relative_to(root).as_posix()
            raw = p.read_text(encoding="utf-8", errors="replace")
            cleaned, st = process_markdown(raw)
            files_scanned += 1
            if st["changed"]:
                files_changed += 1
                total_zwnj += st["zwnj_added"]
                total_arabic += st["arabic_lines_fixed"]
                if args.apply:
                    p.write_text(cleaned, encoding="utf-8")
            if st["ai_tell_hits"]:
                flagged_ai.append({"file": rel, "phrases": st["ai_tell_hits"]})

    summary = {
        "files_scanned": files_scanned,
        "files_needing_orthography_fix": files_changed,
        "applied": args.apply,
        "zwnj_fixes": total_zwnj,
        "arabic_char_lines_fixed": total_arabic,
        "files_with_ai_tell_phrases": len(flagged_ai),
        "ai_tell_details": flagged_ai[:100],
    }
    rep = Path(args.report)
    if not rep.is_absolute():
        rep = root / rep
    rep.parent.mkdir(parents=True, exist_ok=True)
    rep.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
