"""Generate a provenance-aware graph spanning the engineering lab and curriculum."""
import csv
import hashlib
import json
from pathlib import Path
from urllib.parse import quote
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
KNOW = ROOT / "knowledge"
schema_ns = "http://graphml.graphdrawing.org/xmlns"

def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))

def lines(path):
    return [json.loads(line) for line in (ROOT / path).read_text(encoding="utf-8").splitlines()]

def record(path, origin, **extra):
    return {"path":path,"origin":origin,**extra}

def jsonl(path, rows):
    path.write_text("".join(json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n" for row in rows),
                    encoding="utf-8",newline="\n")

class Graph:
    def __init__(self):
        self.nodes = {}
        self.edges = {}
        ontology = load("knowledge/ontology.json")
        self.allowed_types = set(ontology["node_types"])
        self.allowed_edges = set(ontology["relations"])

    def node(self, key, kind, label, provenance, status="authored", confidence=1.0):
        if key in self.nodes or kind not in self.allowed_types:
            raise ValueError((key,kind))
        self.nodes[key] = dict(id=key,type=kind,label=label,provenance=provenance,
                               confidence=confidence,verification=status)

    def edge(self, a, relation, b, provenance, status="static", confidence=1.0):
        if a not in self.nodes or b not in self.nodes or relation not in self.allowed_edges:
            raise ValueError((a,relation,b))
        key = "e:" + hashlib.sha256(f"{a}\0{relation}\0{b}".encode()).hexdigest()[:20]
        if key not in self.edges:
            self.edges[key] = dict(id=key,source=a,target=b,relation=relation,provenance=provenance,
                                   confidence=confidence,verification=status)

    def save(self):
        nodes,edges = list(self.nodes.values()),list(self.edges.values())
        for name,rows in (("nodes",nodes),("edges",edges)):
            jsonl(KNOW / (name+".jsonl"),rows)
            with (KNOW / (name+".csv")).open("w",encoding="utf-8",newline="") as f:
                writer = csv.DictWriter(f,list(rows[0]),lineterminator="\n")
                writer.writeheader()
                for row in rows:
                    writer.writerow({**row,"provenance":json.dumps(row["provenance"],ensure_ascii=False)})
        ET.register_namespace("",schema_ns)
        q = lambda name:f"{{{schema_ns}}}{name}"
        tree = ET.Element(q("graphml"))
        for key,entity in (("label","node"),("type","node"),("verification","all"),("relation","edge")):
            ET.SubElement(tree,q("key"),{"id":key,"for":entity,"attr.name":key,"attr.type":"string"})
        graph = ET.SubElement(tree,q("graph"),{"id":"white-rim","edgedefault":"directed"})
        for row in nodes:
            item = ET.SubElement(graph,q("node"),{"id":row["id"]})
            for key in ("label","type","verification"):
                ET.SubElement(item,q("data"),{"key":key}).text = row[key]
        for row in edges:
            item = ET.SubElement(graph,q("edge"),{k:row[k] for k in ("id","source","target")})
            for key in ("relation","verification"):
                ET.SubElement(item,q("data"),{"key":key}).text = row[key]
        ET.indent(tree,space="  ")
        ET.ElementTree(tree).write(KNOW / "white-rim.graphml",encoding="utf-8",xml_declaration=True)
        return len(nodes),len(edges)

def materials(g):
    modules = load("curriculum/modules.json")
    concepts = load("curriculum/concepts.json")
    categories = {term:key for key,items in load("knowledge/taxonomy.json").items() for term in items}
    evidence = record("curriculum/ledger.json","authored curriculum")
    for module,info in modules.items():
        g.node(module,"module",info["title"],evidence)
        g.node("capstone:"+module,"capstone",info["capstone"],evidence)
        g.edge("capstone:"+module,"PART_OF",module,evidence)
    for term,desc in concepts.items():
        g.node("concept:"+term,categories.get(term,"concept"),term,record("curriculum/concepts.json","authored glossary",definition=desc))
    refs = {row["id"]:row for row in lines("research/source-catalog.jsonl")}
    for key,source in refs.items():
        kind = {"book":"book","chapter":"chapter","video":"video"}.get(source["resource_type"],"resource")
        if key.startswith("FREYA-") and key.removeprefix("FREYA-").isdigit():
            kind = "lecture"
        access = source["verification_status"]
        status = "reachable" if access in {"title_matched","reachable"} else "unconfirmed"
        g.node("ref:"+key,kind,source["title"],record(source["canonical_url"],"curated source",access=access),
               status,0.92 if access=="title_matched" else 0.75)
        for module in source["module_ids"]:
            g.edge(module,"REFERENCES","ref:"+key,evidence,status,0.85)
    items = load("curriculum/ledger.json")
    ladders = ["Unfamiliar","Explain","Model","Implement","Debug and optimize","Extend and teach"]
    for i,title in enumerate(ladders):
        g.node(f"mastery:L{i}","mastery",f"L{i} · {title}",record("curriculum/mastery-rubric.md","assessment"))
        if i:
            g.edge(f"mastery:L{i-1}","PREREQUISITE_OF",f"mastery:L{i}",evidence)
    for item in items:
        key,lab = item["id"],"lab:"+item["lab"]
        g.node(key,"lesson",item["title"],record(item["path"],"authored curriculum"))
        g.node("exercise:"+key,"exercise","Reference fixture for "+key,record("labs/data/cases.json","executable case",case=key),"fixture")
        if lab not in g.nodes:
            g.node(lab,"experiment",item["lab"],record("labs/run.py","offline lab"),"fixture")
        g.edge(key,"PART_OF",item["module"],evidence)
        g.edge("exercise:"+key,"USES",lab,evidence,"fixture")
        g.edge("exercise:"+key,"ASSESSES",key,evidence,"fixture")
        g.edge("exercise:"+key,"ASSESSES","mastery:L2",evidence,"fixture")
        if item["capstone"]:
            g.edge("capstone:"+item["module"],"ASSESSES","mastery:L3",evidence)
            g.edge(key,"DEMONSTRATES","capstone:"+item["module"],evidence)
        for term in item["concepts"]:
            g.edge(key,"TEACHES","concept:"+term,evidence)
        for key_ref in item["sources"]:
            ref = "ref:"+key_ref
            g.edge(key,"REFERENCES",ref,evidence)
    for item in items:
        for dep in item["prerequisites"]:
            g.edge(dep,"PREREQUISITE_OF",item["id"],evidence)
        for aid in item["anchors"]:
            g.edge(item["id"],"REFERENCES",aid,evidence)
    for ref in refs.values():
        for concept in ref["concept_ids"]:
            g.edge("ref:"+ref["id"],"EXPLAINS","concept:"+concept,evidence,"authored",0.8)

def engine(g):
    anchors = load("engineering/source-analysis/anchors.json")
    for item in anchors:
        source = item["source_file"]
        key = "source:"+source
        system = "system:"+source.split("/")[1] if source.startswith(("Source/","Data/")) else "system:"+source.split("/")[0]
        provenance = record(item["url"],"pinned upstream",sha=item["sha"],line=item["line"])
        if system not in g.nodes:
            g.node(system,"engine_system",system.split(":")[1],provenance,"static")
        if key not in g.nodes:
            g.node(key,"source_file",source,provenance,"static")
            g.edge(key,"PART_OF",system,provenance)
        binding = item["id"] in {"OG-AS-INPUT","OG-AS-CAMERA","OG-AS-DEBUG","OG-AS-CLOCK","OG-AS-OBJECTS",
                                  "OG-AS-CHARACTERS","OG-AS-CHAR-ID","OG-AS-SOUND"}
        g.node(item["id"],"api" if binding else "symbol",item["summary"],provenance,"static")
        g.edge(item["id"],"DEFINED_IN",key,provenance)
        if binding:
            g.edge(system,"EXPOSES",item["id"],provenance)
    file = "engineering/call-graphs/calls.tsv"
    for entry in (ROOT/file).read_text(encoding="utf-8").splitlines()[1:]:
        start,end,relation,note = entry.split("|")
        g.edge(start,relation,end,record(file,"pinned direct or ordered evidence",note=note))
    g.node("assumption:generic-hook","concept","Historical generic Hook draft",record("research/sources.psv","historical draft"),"historical",0.7)
    g.edge("OG-MOD-HOOK","CONTRADICTS","assumption:generic-hook",record("engineering/api-catalog/EXTENSIONS.md","source review"),"static",0.92)

def requirements(g):
    registry = load("knowledge/evidence-registry.json")
    for key,(label,entry,status) in registry["tests"].items():
        g.node(key,"test",label,record(entry,"test registry"),status)
    for key,(label,entry,test) in registry["experiments"].items():
        experiment = "experiment:"+key
        g.node(experiment,"experiment",label,record(entry,"project experiment"),g.nodes[test]["verification"])
        g.edge(experiment,"VERIFIED_BY",test,record(entry,"test mapping"),g.nodes[test]["verification"])
    task_record = record("workspace/TASKS.json","project backlog")
    all_tasks = load("workspace/TASKS.json")
    states = {"statically verified":"static","runtime verified":"fixture","blocked":"pending","requires approval":"required_approval"}
    for t in all_tasks:
        g.node(t["id"],"task",t["description"],task_record,states.get(t["status"],"authored"))
        g.edge(t["id"],"VERIFIED_BY",t["validation"],task_record,g.nodes[t["validation"]]["verification"])
    for t in all_tasks:
        for dep in t["dependencies"]:
            g.edge(t["id"],"DEPENDS_ON",dep,task_record)
    evidence = record("workspace/REQUIREMENTS.json","master execution requirements")
    for r in load("workspace/REQUIREMENTS.json"):
        g.node(r["id"],"requirement",r["title"],evidence)
        for lesson in r["lessons"]:
            g.edge(lesson,"TEACHES",r["id"],evidence)
        for task in r["tasks"]:
            g.edge(task,"IMPLEMENTS",r["id"],evidence,g.nodes[task]["verification"])
        for experiment in r["experiments"]:
            g.edge(r["id"],"SUPPORTED_BY","experiment:"+experiment,evidence)
        for test in r["tests"]:
            g.edge(test,"VALIDATES",r["id"],evidence,g.nodes[test]["verification"])
    g.node("decision:D01","decision","Script-first and pinned reference",
           record("engineering/decisions/0001-script-first.md","decision"))
    g.edge("decision:D01","USES","OG-HOOK",evidence)
    g.edge("decision:D01","EXTENDS","system:Game",evidence)
    variants = [p for p in sorted((ROOT/"mod").rglob("*")) if p.is_file()]
    variants.extend(p for p in sorted((ROOT/"assets/characters").glob("Nila*")) if p.is_file())
    for path in variants:
        relative = path.relative_to(ROOT).as_posix()
        node = "asset:"+relative
        g.node(node,"asset",path.name,record(relative,"original project asset"),"static")
        g.edge(node,"PART_OF","G5" if "characters/" in relative else "G1",record(relative,"project package"))

def main():
    g = Graph()
    engine(g)
    materials(g)
    requirements(g)
    import sys
    if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
    from tools.mastery_graph import add
    add(g)
    nodes,edges=g.save()
    defs = load("curriculum/concepts.json")
    (KNOW/"glossary.md").write_text("# واژه‌نامه\n\n"+"\n".join(
        f"- **{k}** — {v}" for k,v in sorted(defs.items()))+"\n",encoding="utf-8",newline="\n")
    print(f"{nodes} nodes and {edges} edges")

if __name__=="__main__":
    main()
