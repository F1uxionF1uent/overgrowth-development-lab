"""Export the source ledger and record access checks without storing third-party pages."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from datetime import datetime
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "research"
DEFAULT_FREE = {
    "C01": "OG-REPO", "C02": "NYSTROM", "C03": "DUNN", "C04": "GL-COORD",
    "C05": "FGC", "C06": "BLEND-ANIM", "C07": "REDBLOB", "C08": "REYNOLDS",
    "C09": "LEVELBOOK", "C10": "INK", "C11": "ACCESS", "C12": "GHSKILLS",
}

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_title = False
        self.title = ""
        self.anchors = set()

    def handle_starttag(self, tag, attrs):
        self.in_title = self.in_title or tag == "title"
        for key, value in attrs:
            if key == "id" and value:
                self.anchors.add(value)

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data

def load_sources():
    evidence_file = HERE / "verified-sections.json"
    sections = json.loads(evidence_file.read_text(encoding="utf-8")) if evidence_file.exists() else {}
    found = []
    used_ids, used_urls = set(), set()
    for file in (HERE / "sources.psv", HERE / "additional-sources.psv"):
        if not file.exists():
            continue
        for line in file.read_text(encoding="utf-8").splitlines():
            if not line or line.startswith("#"):
                continue
            key, title, author, year, kind, url, access, section, modules, *extra = line.split("|")
            modules = modules.split()
            if key in used_ids or url.rstrip("/") in used_urls:
                raise ValueError(f"Duplicate source ID or URL: {key}")
            used_ids.add(key)
            used_urls.add(url.rstrip("/"))
            meta = dict(item.split("=", 1) for item in extra[0].split(";") if item) if extra else {}
            verified = sections.get(key, {})
            isbn = meta.get("isbn")
            free = DEFAULT_FREE[modules[0]] if access != "free" else None
            found.append(dict(id=key, title=title, authors=[item.strip() for item in author.split(";")],
                              publication_year=int(year) if year else None, edition=meta.get("edition"),
                              resource_type=kind, canonical_url=url, access_url=url,
                              purchase_url=url if access == "purchase" else meta.get("buy"),
                              library_url="https://search.worldcat.org/search?q=" + quote(isbn or title + " " + author.split(";")[0])
                              if kind == "book" and access != "free" else None,
                              doi=meta.get("doi"), isbn=isbn, license=meta.get("license"),
                              access_status=access, language=meta.get("language", "en"), duration=verified.get("duration", meta.get("duration")),
                              relevant_sections=[section], verified_sections=verified.get("sections",[]),
                              section_evidence=verified.get("evidence"), module_ids=modules,
                              lesson_ids=[], concept_ids=[], free_alternative_id=free,
                              source_quality=("secondary" if kind in {"secondary", "directory"} else
                                              "reference_material" if kind in {"article", "website", "channel", "interactive"} else "first_party_or_publisher"),
                              verification_status="unchecked", verified_at=None, notes=meta.get("note", "")))
    return found

def call(record):
    url = record["canonical_url"].replace(" ", "%20")
    try:
        with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; OvergrowthResearch/1.0)"}),
                     timeout=10) as response:
            status = response.status
            final = response.geturl()
            page = Page()
            if "html" in response.headers.get("Content-Type", "").lower():
                page.feed(response.read(393216).decode("utf-8", errors="replace"))
            terms = set(re.findall(r"[a-z0-9]{3,}", record["title"].lower()))
            observed = set(re.findall(r"[a-z0-9]{3,}", page.title.lower()))
            overlap = terms & observed - {"the", "for", "and", "with", "documentation", "official", "guide", "introduction"}
            bad_title = any(value in page.title.lower() for value in ("not found", "access denied", "page missing", "just a moment", "request rejected"))
            parts = urlsplit(final)
            auth_redirect = bool(re.search(r"/(?:sign[_-]?in|login|signin|consent)(?:/|$)", parts.path, re.I))
            fragment = urlsplit(url).fragment
            return dict(status="blocked_page" if bad_title or auth_redirect else "title_matched" if overlap else "reachable",
                        http=status, final_url=final, page_title=" ".join(page.title.split())[:240],
                        fragment_observed=bool(fragment and fragment in page.anchors))
    except HTTPError as error:
        return dict(status="not_found" if error.code in (404, 410) else "restricted" if error.code in (401, 403, 429) else "http_error",
                    http=error.code, final_url=error.geturl())
    except (URLError, ValueError, OSError) as error:
        return dict(status="unconfirmed", detail=str(error)[:240])

def map_lessons(records):
    registry = ROOT / "curriculum/ledger.json"
    if registry.exists():
        lessons = json.loads(registry.read_text(encoding="utf-8"))
        for source in records:
            matching = [lesson for lesson in lessons if source["id"] in lesson["sources"]]
            source["lesson_ids"] = [lesson["id"] for lesson in matching]
            source["concept_ids"] = sorted({concept for lesson in matching for concept in lesson["concepts"]})

def save_jsonl(path, records):
    path.write_text("".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records),
                    encoding="utf-8", newline="\n")

def main(check):
    records = load_sources()
    evidence = HERE / "access-evidence.jsonl"
    if check:
        try:
            now = datetime.now(ZoneInfo("Asia/Tehran")).isoformat(timespec="seconds")
        except ZoneInfoNotFoundError:
            now = datetime.now().astimezone().isoformat(timespec="seconds")
        checked = {}
        with ThreadPoolExecutor(max_workers=14) as pool:
            requests = {pool.submit(call, record): record["id"] for record in records}
            for i, job in enumerate(as_completed(requests), 1):
                key = requests[job]
                checked[key] = dict(id=key, checked_at=now, **job.result())
                if i % 25 == 0:
                    print(f"Checked {i}/{len(records)}", flush=True)
        save_jsonl(evidence, [checked[record["id"]] for record in records])
    else:
        checked = {test["id"]: test for test in (json.loads(row) for row in evidence.read_text(encoding="utf-8").splitlines())} if evidence.is_file() else {}
    for item in records:
        record = checked.get(item["id"])
        if record:
            item["verification_status"] = record["status"]
            item["verified_at"] = record["checked_at"]
            item["observed_section_anchor"] = record.get("fragment_observed", False)
        else:
            item["observed_section_anchor"] = False
    map_lessons(records)
    save_jsonl(HERE / "source-catalog.jsonl", records)
    with (HERE / "source-catalog.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        for item in records:
            writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, list) else value
                             for key, value in item.items()})
    out = ["# Source catalog", "", "Read the module’s free route first. Access results and content claims have separate evidence.",
           "", "| ID | Source | Route | Modules | Section to study | Access check |",
           "| --- | --- | --- | --- | --- | --- |"]
    for item in records:
        alt = f" · free: {item['free_alternative_id']}" if item["free_alternative_id"] else ""
        url = item["canonical_url"].replace(" ", "%20")
        out.append(f"| {item['id']} | [{item['title']}]({url}) | {item['access_status']}{alt} | "
                   f"{', '.join(item['module_ids'])} | {item['relevant_sections'][0]} | {item['verification_status']} |")
    (HERE / "source-catalog.md").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    shelves = {
        "books":{"book","book_series"}, "courses":{"course"}, "videos":{"video","channel"},
        "papers":{"paper"}, "documentation":{"documentation","standard","chapter"},
        "repositories":{"repository","source_file"},
    }
    for folder,kinds in shelves.items():
        path = HERE / folder / "README.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        entries = [f"# {folder.title()}", "", "[Full catalog](../source-catalog.md)", ""]
        for reference in records:
            if reference["resource_type"] not in kinds:
                continue
            label = reference["title"]
            url = reference["access_url"].replace(" ","%20")
            notes = [reference["relevant_sections"][0]]
            if reference["library_url"]:
                notes.append(f"[Library search]({reference['library_url']})")
            if reference["free_alternative_id"]:
                notes.append("Free option " + reference["free_alternative_id"])
            entries.append(f"- **{reference['id']}** · {label}. {' · '.join(notes)}. [Source]({url})")
        path.write_text("\n".join(entries)+"\n", encoding="utf-8", newline="\n")
    print({v: sum(r["verification_status"] == v for r in records) for v in sorted({r["verification_status"] for r in records})})

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check-network", action="store_true", help="Refresh HTTP, page-title and literal fragment evidence")
    main(p.parse_args().check_network)
