"""Validate the authored course, mod, source ledger, graph, evidence and artifact integrity."""
import argparse
import ast
from collections import Counter, defaultdict, deque
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.deploy_mod import contents
from scripts.generate_arena import main as check_arena
from scripts.generate_cues import output as check_cues

def must(expression,error):
    if not expression:
        raise ValueError(error)

def load(path):
    return json.loads((ROOT/path).read_text(encoding="utf-8"))

def jsonlines(path):
    return [json.loads(line) for line in (ROOT/path).read_text(encoding="utf-8").splitlines()]

def tracked():
    stream=subprocess.check_output(["git","ls-files","--cached","--others","--exclude-standard","-z"],cwd=ROOT)
    return [ROOT/path for path in sorted(set(stream.decode().split("\0"))-{""}) if (ROOT/path).is_file()]

def validid(record):
    return bool(re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z._:/-]*",record["id"]))

def by_id(records):
    keys = {record["id"]:record for record in records}
    must(len(keys)==len(records) and all(validid(row) for row in records),"Duplicate or invalid IDs")
    return keys

def acyclic(nodes,links):
    adjacent=defaultdict(set)
    indegree=Counter({node:0 for node in nodes})
    for start,end in links:
        must(start in indegree and end in indegree,f"Undefined endpoint: {start} -> {end}")
        must(end not in adjacent[start],f"Duplicate prerequisite: {start} -> {end}")
        adjacent[start].add(end)
        indegree[end]+=1
    queue=deque(node for node in nodes if indegree[node]==0)
    seen=0
    while queue:
        key=queue.popleft()
        seen+=1
        for adjacent_node in adjacent[key]:
            indegree[adjacent_node]-=1
            if indegree[adjacent_node]==0:
                queue.append(adjacent_node)
    must(seen==len(nodes),"Prerequisite or task dependency cycle")

def file_scope():
    files=tracked()
    reference_count=0
    errors=[]
    matchers=re.compile(r"(?<!!)\[[^\n\[\]]+\]\(([^\n)]+)\)|!\[[^\n\[\]]*\]\(([^\n)]+)\)")
    for path in files:
        if path.suffix==".json":
            json.loads(path.read_text(encoding="utf-8"))
        elif path.suffix==".py":
            ast.parse(path.read_text(encoding="utf-8"),filename=str(path))
        elif path.suffix==".md":
            for match in matchers.finditer(path.read_text(encoding="utf-8")):
                target=(match.group(1) or match.group(2)).strip("<>")
                url=urlsplit(target)
                if url.scheme or not url.path or target.startswith("//"):
                    continue
                reference_count+=1
                if not (path.parent/unquote(url.path)).exists():
                    errors.append(f"{path.relative_to(ROOT)} -> {target}")
    must(not errors,"Broken local Markdown references:\n"+"\n".join(errors))
    workflow=ROOT/".github/workflows/validate.yml"
    text=workflow.read_text(encoding="utf-8")
    must(all(token in text for token in ("workflow_dispatch","runs-on","python3 scripts/run_ci.py","contents: read")),
         "Workflow contract not found")
    try:
        import yaml
    except ImportError:
        pass
    else:
        parsed=yaml.safe_load(text)
        must(isinstance(parsed,dict) and "on" in parsed and "jobs" in parsed,"Workflow YAML parse")
    return len(files),reference_count

def curriculum():
    items=load("curriculum/ledger.json")
    byid=by_id(items)
    spec=load("curriculum/curriculum.yaml") # JSON-compatible YAML 1.2
    modules=load("curriculum/modules.json")
    must(spec["hours"]==300 and spec["weeks"]==24 and len(modules)==12 and spec["lessons"]==items,"Course metadata")
    must(len(items)==101,"Unexpected lesson count")
    acyclic(modules,[(req,key) for key,mod in modules.items() for req in mod["prerequisites"]])
    graph=load("curriculum/prerequisite-graph.json")
    must({row["id"] for row in graph["nodes"]}==set(byid),"Lesson graph node coverage")
    links=[(row["source"],row["target"]) for row in graph["edges"]]
    must(set(links)=={(parent,row["id"]) for row in items for parent in row["prerequisites"]},"Lesson prerequisites differ")
    acyclic(byid,links)
    caps=Counter(r["module"] for r in items if r["capstone"])
    must(caps==Counter({mid:1 for mid in modules}),"Capstone coverage")
    totals=Counter()
    refs=by_id(jsonlines("research/source-catalog.jsonl"))
    anchors=by_id(load("engineering/source-analysis/anchors.json"))
    sections=("## مسئله و هدف","## مدل از اصول اولیه","## تعریف‌ها و قرارداد","## مثال و آزمایش",
              "## پیاده‌سازی و آزمون","### شرط قبولی","### خطا و عیب‌یابی","## بازیابی فعال و سنجش","## مراجع و وضعیت شواهد")
    for row in items:
        key=row["id"]
        totals[row["module"]]+=row["study_min"]+row["implementation_min"]
        must(set(row["sources"])<=set(refs) and set(row["anchors"])<=set(anchors),f"Source or pin lookup for {key}")
        must(row["artifact"] and row["concepts"] and row["sources"],f"Lesson ledger incomplete {key}")
        body=(ROOT/row["path"]).read_text(encoding="utf-8")
        must(body.startswith("---\n") and all(section in body for section in sections) and
             f"python -m labs.run {key}" in body and len(body)>1500,f"Incomplete lesson {key}")
        must((ROOT/row["solution"]).stat().st_size>260,f"Empty solution {key}")
    must(totals==Counter({key:row["hours"]*60 for key,row in modules.items()}),"Module budgets differ")
    must(set(load("curriculum/progress.json")["progress"])==set(byid),"Progress IDs differ")
    must(set(load("labs/data/cases.json"))==set(byid),"Fixture IDs differ")
    return len(items),len(modules)

def catalog():
    rows=jsonlines("research/source-catalog.jsonl")
    ids=by_id(rows)
    observed=by_id(jsonlines("research/access-evidence.jsonl"))
    must(set(ids)==set(observed),"Observation IDs differ")
    urlkeys=set()
    for r in rows:
        key=r["id"]
        url=r["canonical_url"].rstrip("/")
        must(urlsplit(url).scheme in ("https","http") and url not in urlkeys,f"Bad/duplicate URL {key}")
        urlkeys.add(url)
        must(r["module_ids"] and r["relevant_sections"] and r["authors"] and r["verified_at"],f"Incomplete source {key}")
        must(observed[key]["status"]==r["verification_status"],f"Out-of-date source {key}")
        must(r["access_status"]=="free" or r["free_alternative_id"] in ids,f"No free route for {key}")
        if r["free_alternative_id"]:
            must(ids[r["free_alternative_id"]]["access_status"]=="free",f"Alternative for {key} is not a free record")
    with (ROOT/"research/source-catalog.csv").open(encoding="utf-8",newline="") as f:
        must([r["id"] for r in csv.DictReader(f)]==list(ids),"CSV source IDs differ")
    return len(ids),Counter(row["verification_status"] for row in rows)

def native_mod():
    base=ROOT/"mod"
    package=contents(base)
    must(len({key.casefold() for key in package})==len(package),"Case-colliding mod paths")
    manifest=ET.parse(base/"mod.xml").getroot()
    must(manifest.tag=="Mod" and all(manifest.findtext(f) for f in ("Id","Name","Author","Category","Description","Version")),"Manifest required metadata")
    must(re.fullmatch(r"[a-z0-9-]+",manifest.findtext("Id")),"Manifest ID")
    must(re.fullmatch(r"[0-9a-z.-]+",manifest.findtext("Version")),"Manifest version")
    must(not any(manifest.findall(key) for key in ("Hook","OverloadFile","LevelHookFile")),"Manifest keeps scope local")
    types=Counter()
    def asset(relative):
        normalized=PurePosixPath(relative)
        must(str(normalized)==relative and not normalized.is_absolute() and
             ".." not in normalized.parts and "[" not in relative and "\\" not in relative and ":" not in relative,
             f"Nonportable path: {relative}")
        must(relative in package,f"Missing local asset: {relative}")
        return base/relative
    asset("Data/"+manifest.findtext("Thumbnail"))
    levels=manifest.findall("Level")
    must(len(levels)==2 and len({x.attrib["id"] for x in levels})==2,"Expected two unique native levels")
    for entry in levels:
        asset("Data/"+entry.attrib["thumbnail"])
        root=ET.parse(asset("Data/Levels/"+entry.attrib["path"])).getroot()
        must(root.tag=="Level" and root.findtext("Type")=="saved","Native level root/type")
        asset("Data/Scripts/"+root.findtext("Script"))
        asset(root.findtext("Sky/DomeTexture"))
        objects=root.findall("ActorObjects/EnvObject")
        ids={int(item.attrib["id"]) for item in objects}
        must(len(ids)==len(objects) and {11,12}<=ids,"Native object IDs or course gates")
        for item in objects:
            obj=ET.parse(asset(item.attrib["type_file"])).getroot()
            must(obj.tag=="Object" and obj.findtext("ShaderName")=="envobject #TANGENT","Known object shader")
            for key in ("Model","ColorMap","NormalMap"):
                asset(obj.findtext(key))
            must(all(math.isfinite(float(item.get(f"{key}{i}"))) for key in ("t","s") for i in range(3)),"Object matrix")
    for file in package:
        types[Path(file).suffix]+=1
        must(Path(file).suffix in {".xml",".as",".obj",".png",".wav"} and
             (file=="mod.xml" or "/f1ux-arena/" in file),f"Untracked ownership {file}")
        if file.endswith(".xml"):
            ET.parse(asset(file))
    check_arena(True)
    check_cues(True)
    archive=ROOT/"releases/White-Rim-v0.1.0.zip"
    hashline=(ROOT/"releases/White-Rim-v0.1.0.sha256").read_text(encoding="utf-8").split()[0]
    must(hashlib.sha256(archive.read_bytes()).hexdigest()==hashline,"Release checksum differs")
    prefix=manifest.findtext("Id")+"/"
    with ZipFile(archive) as zipfile:
        members=zipfile.namelist()
        must(len(members)==len(package) and all(name.startswith(prefix) for name in members),"ZIP path scope")
        actual={n.removeprefix(prefix):hashlib.sha256(zipfile.read(n)).hexdigest() for n in members}
        must(not zipfile.testzip() and actual==package,"Package bytes differ from release artifact")
    return len(package),len(levels),types

def knowledge():
    nodes=by_id(jsonlines("knowledge/nodes.jsonl"))
    edges=by_id(jsonlines("knowledge/edges.jsonl"))
    ontology=load("knowledge/ontology.json")
    statuses=set(ontology["verification_labels"])
    try:
        import jsonschema
    except ImportError:
        validator=None
    else:
        schema=load("knowledge/schemas/graph.schema.json")
        jsonschema.Draft202012Validator.check_schema(schema)
        validator=jsonschema.Draft202012Validator(schema)
    requirements=by_id(load("workspace/REQUIREMENTS.json"))
    tasks=by_id(load("workspace/TASKS.json"))
    acyclic(tasks,[(dep,row["id"]) for row in tasks.values() for dep in row["dependencies"]])
    for node in nodes.values():
        must(node["type"] in ontology["node_types"],f"Invalid type {node['id']}")
    linkset=set()
    for edge in edges.values():
        must(edge["source"] in nodes and edge["target"] in nodes and edge["relation"] in ontology["relations"],
             f"Dangling graph relation {edge['id']}")
        linkset.add((edge["source"],edge["relation"],edge["target"]))
    must(len(linkset)==len(edges),"Duplicate graph statement")
    for row in [*nodes.values(),*edges.values()]:
        must(row["verification"] in statuses and 0<=row["confidence"]<=1 and
             row["provenance"]["path"] and row["provenance"]["origin"],f"Provenance {row['id']}")
        if validator:
            validator.validate(row)
    acyclic(nodes,[(e["source"],e["target"]) for e in edges.values() if e["relation"]=="PREREQUISITE_OF"])
    for key,r in requirements.items():
        expected=[(x,"TEACHES",key) for x in r["lessons"]]
        expected += [(x,"IMPLEMENTS",key) for x in r["tasks"]]
        expected += [(key,"SUPPORTED_BY","experiment:"+x) for x in r["experiments"]]
        expected += [(x,"VALIDATES",key) for x in r["tests"]]
        must(r["lessons"] and r["tasks"] and r["experiments"] and r["tests"] and
             set(expected)<=linkset,f"Broken requirement evidence: {key}")
    q="{http://graphml.graphdrawing.org/xmlns}"
    graph=ET.parse(ROOT/"knowledge/white-rim.graphml").getroot().find(q+"graph")
    must({x.attrib["id"] for x in graph.findall(q+"node")}==set(nodes),"GraphML node IDs differ")
    actual={x.attrib["id"]:(x.attrib["source"],x.attrib["target"]) for x in graph.findall(q+"edge")}
    must(actual=={i:(row["source"],row["target"]) for i,row in edges.items()},"GraphML edge IDs differ")
    for kind,expected in (("nodes",nodes),("edges",edges)):
        with (ROOT/f"knowledge/{kind}.csv").open(encoding="utf-8",newline="") as f:
            must([x["id"] for x in csv.DictReader(f)]==list(expected),f"CSV {kind} IDs differ")
    return len(nodes),len(edges),len(requirements)

def engine():
    coverage=load("engineering/source-analysis/coverage.json")
    pin=load("upstream/pin.json")["commit"]
    records=load("engineering/source-analysis/anchors.json")
    must(pin==coverage["commit"] and len(records)==coverage["anchors"],"Pin coverage differs")
    for path,key in (
        ("source-analysis/inventory","tracked_entries"),("api-catalog/registrations","registrations"),
        ("api-catalog/symbol-candidates","symbol_candidates"),("dependency-graphs/includes","include_edges"),
        ("asset-pipelines/data-literals","asset_literals"),("asset-pipelines/xml-references","xml_references"),
    ):
        with gzip.open(ROOT/"engineering"/(path+".csv.gz"),"rt",encoding="utf-8",newline="") as handle:
            must(sum(1 for _ in csv.DictReader(handle))==coverage[key],f"Export count differs for {key}")
    for anchor in records:
        must(anchor["sha"]==pin and anchor["line"]>0 and pin in anchor["url"],f"Wrong immutable anchor {anchor}")
        source=ROOT/"upstream/overgrowth"/anchor["source_file"]
        if source.is_file():
            line=source.read_text(encoding="utf-8",errors="replace").splitlines()[anchor["line"]-1]
            must(anchor["symbol_or_literal"] in line,f"Source anchor mismatch: {anchor['id']}")
    return coverage["tracked_entries"],coverage["text_scanned"],len(records)

def manim():
    catalog=load("visualizations/manim/catalog.json")
    tree=ast.parse((ROOT/catalog["file"]).read_text(encoding="utf-8"))
    classes={n.name:n for n in tree.body if isinstance(n,ast.ClassDef)}
    lesson={r["id"] for r in load("curriculum/ledger.json")}
    names={r["name"] for r in catalog["scenes"]}
    must(len(names)==len(catalog["scenes"])==32,"Manim scene ID count")
    for entry in catalog["scenes"]:
        must(entry["name"] in classes and entry["expected"] and entry["lessons"] and
             set(entry["lessons"])<=lesson,f"Manim metadata: {entry['name']}")
    return len(names)

def main():
    print("PASS source exports",engine())
    print("PASS curriculum",curriculum())
    print("PASS catalog",catalog())
    print("PASS graph",knowledge())
    print("PASS mod and archive",native_mod())
    print("PASS Manim source",manim())
    print("PASS repository paths and syntax",file_scope())

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        main()
    except (ValueError,KeyError,TypeError,IndexError,AttributeError,FileNotFoundError) as error:
        raise SystemExit(f"FAIL: {error}") from error
