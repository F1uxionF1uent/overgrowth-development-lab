"""Index the pinned Phoenix source, separating registration evidence and syntax candidates."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PINS = ROOT / "upstream/pin.json"
OUT = ROOT / "engineering"
BINDING = re.compile(r'\bRegister(GlobalFunction|GlobalProperty|ObjectMethod|ObjectProperty|ExpectedFunction)\s*\(\s*"([^"\n]+)"(?:\s*,\s*"([^"\n]+)")?')
INCLUDE = re.compile(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]', re.M)
CPP = re.compile(r'^\s*(?:[\w:<>&*]+\s+)+([\w:]+::[~\w]+)\s*\(')
SCRIPT = re.compile(r'^\s*(?:[\w<>@&]+\s+)+([a-zA-Z_]\w*)\s*\([^;]*\)\s*\{')
ASSET = re.compile(r'["\'](Data/[A-Za-z0-9_./ -]+\.(?:xml|as|obj|png|dds|ogg|anm|hybrid|phxbn|tga|wav))["\']', re.I)
REPO = "https://github.com/WolfireGames/overgrowth"

def json_file(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

def table(path, names, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".gz":
        with path.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as packed:
            with io.TextIOWrapper(packed, encoding="utf-8", newline="") as output:
                writer = csv.writer(output, lineterminator="\n")
                writer.writerow(names)
                writer.writerows(rows)
    else:
        with path.open("w", encoding="utf-8", newline="") as output:
            writer = csv.writer(output, lineterminator="\n")
            writer.writerow(names)
            writer.writerows(rows)

def inventory(source, commit):
    raw = subprocess.check_output(["git", "-C", str(source), "ls-tree", "-r", "-z", commit])
    for record in raw.split(b"\0"):
        if record:
            meta, filename = record.decode("utf-8").split("\t", 1)
            mode, kind, object_id = meta.split()
            yield filename, mode, kind, object_id

def read_source(source, path):
    return path, (source / path).read_text(encoding="utf-8", errors="replace")

def anchor_records(contents, pin):
    rows = []
    path = OUT / "source-analysis/anchors.tsv"
    for specification in path.read_text(encoding="utf-8").splitlines():
        if not specification or specification.startswith("#"):
            continue
        key, relative, match, summary = specification.split("|", 3)
        candidates = [line_number for line_number, line in enumerate(contents[relative].splitlines(), 1) if match in line]
        if len(candidates) == 0:
            raise SystemExit(f"Missing source anchor {key} in {relative}: {match}")
        line = candidates[0]
        rows.append(dict(id=key, source_file=relative, line=line, symbol_or_literal=match,
                         summary=summary, sha=pin, mode="static", occurrences=len(candidates),
                         url=f"{REPO}/blob/{pin}/{relative}#L{line}"))
    return rows

def xml_dependencies(path, text):
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return
    for node in root.iter():
        for value in ([node.text.strip()] if node.text else []) + list(node.attrib.values()):
            if value.startswith("Data/") and not any(c in value for c in "\r\n"):
                yield path, node.tag, value

def generate(source):
    pin = json.loads(PINS.read_text(encoding="utf-8"))["commit"]
    head = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    if pin != head:
        raise SystemExit(f"Wrong engine revision: {head}")
    files = list(inventory(source, pin))
    roots = Counter(Path(path).parts[0] for path, *_ in files)
    scoped = [
        path for path, _, kind, _ in files
        if kind == "blob" and (
            path.startswith(("Source/", "Data/Scripts/", "Data/GLSL/", "Data/BlenderScript/"))
            or path in {"Projects/CMakeLists.txt", "COMPILING.md"}
            or (path.startswith("Data/") and "/" not in path[5:] and path.endswith(".xml"))
        ) and (path.endswith((".cpp", ".h", ".hpp", ".c", ".as", ".vert", ".frag", ".geom",
                                  ".glsl", ".xml", ".py", ".tess_eval", ".tess_ctrl")) or path in
              {"Projects/CMakeLists.txt", "COMPILING.md"})
    ]
    missing = [path for path in scoped if not (source / path).is_file()]
    if missing:
        raise SystemExit(f"Sparse checkout missing {len(missing)} scoped files: {missing[:3]}")
    answers = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        answers.update(pool.map(lambda path: read_source(source, path), scoped))
    anchors = anchor_records(answers, pin)
    bindings, symbols, includes, literals, xml = [], [], [], [], []
    groups = Counter()
    for path, body in answers.items():
        parts = Path(path).parts
        groups["/".join(parts[:2])] += 1
        for i, line in enumerate(body.splitlines(), 1):
            if line.lstrip().startswith(("//", "*", "/*")):
                continue
            for match in BINDING.finditer(line):
                kind, first, second = match.groups()
                bindings.append((path, i, kind, first if second else "", second or first))
            pattern = SCRIPT if path.endswith(".as") else CPP
            if path.endswith((".as", ".c", ".cpp", ".h", ".hpp")):
                match = pattern.match(line)
                if match:
                    symbols.append((path, i, match[1]))
            match = INCLUDE.match(line)
            if match:
                includes.append((path, i, match[1]))
            for match in ASSET.finditer(line):
                literals.append((path, i, match[1]))
        if path.endswith(".xml"):
            xml.extend(xml_dependencies(path, body))
    json_file(OUT / "source-analysis/anchors.json", anchors)
    table(OUT / "source-analysis/inventory.csv.gz", ["path", "mode", "kind", "git_object"], files)
    table(OUT / "api-catalog/registrations.csv.gz", ["path", "line", "registration", "object", "declaration"], bindings)
    table(OUT / "api-catalog/symbol-candidates.csv.gz", ["path", "line", "symbol"], symbols)
    table(OUT / "dependency-graphs/includes.csv.gz", ["from", "line", "target_literal"], includes)
    table(OUT / "asset-pipelines/data-literals.csv.gz", ["from", "line", "target_literal"], literals)
    table(OUT / "asset-pipelines/xml-references.csv.gz", ["source", "element", "target"], xml)
    counts = dict(commit=pin, tracked_entries=len(files), tracked_by_root=roots,
                  text_scanned=len(scoped), scanned_by_subtree=groups, anchors=len(anchors),
                  registrations=len(bindings), symbol_candidates=len(symbols), include_edges=len(includes),
                  asset_literals=len(literals), xml_references=len(xml))
    json_file(OUT / "source-analysis/coverage.json", counts)
    print(json.dumps(counts, ensure_ascii=False))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "upstream/overgrowth")
    generate(parser.parse_args().source)
