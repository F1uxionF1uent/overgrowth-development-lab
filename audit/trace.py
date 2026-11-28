"""Recreate the original-directive evidence matrix from the preserved text."""
import csv
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "audit"
BASE = json.loads((AUDIT / "baseline/snapshot.json").read_text())["github_commit"]
# Scopes are deliberately conservative. A fixture passing cannot promote a native game claim.
SCOPES = {
 "repo": ("README.md; upstream/pin.json; audit/baseline/tree.tsv", "observed", "private repository, recorded Git tree and pinned source", "pass", "Private Auxiliary/Proprietary are excluded.", "Retain the immutable public pin."),
 "native": ("design/GDD.md; mod/mod.xml; reports/NATIVE-SMOKE.md; experiments/vertical_slice.py", "partial", "two native level documents and compiled script fixture", "fixture pass; installed game pending", "Original character, campaign, modes, UI/audio/VFX and target performance have varying native maturity.", "Use the N1–N9 run sheet on the licensed Windows installation."),
 "course": ("curriculum/ledger.json; curriculum/authored; assessments; audit/baseline/lesson-review.csv", "authored; fixture-checked", "full text, separate keys, boundary rubrics, corpus and anchor inspection", "101 reference fixtures passed", "Assessment of learner mastery and all external locators require separate evidence.", "Keep each lesson and original key address stable."),
 "research": ("research/source-catalog.jsonl; research/access-evidence.jsonl; research/verified-sections.json", "mixed evidence", "229 baseline records with per-source retrieval status", "stored records and references passed", "A reachable landing page cannot establish an edition, chapter or timestamp.", "Use checked alternatives and verify missing metadata against first parties."),
 "graph": ("knowledge/ontology.json; knowledge/nodes.jsonl; knowledge/edges.jsonl; knowledge/white-rim.graphml","verified structure","unique IDs, endpoints, provenance, prerequisites and export agreement","pass","Most edges describe curricular or static evidence.","Preserve old IDs and check equivalence edge by edge."),
 "engine": ("engineering/source-analysis/anchors.json; engineering/api-catalog; engineering/dependency-graphs; engineering/call-graphs/calls.tsv","static evidence","63 source anchors and six machine indexes on the engine pin","pass","Call map is curated and lexical candidates may exceed actual symbols; installed header dumps pending.","Use the real build for runtime-only declarations."),
 "visual": ("visualizations/manim/catalog.json; visualizations/manim/scenes.py; visualizations/diagrams/fixture-plates.png; labs","source and independent fixtures","syntax, 32 named scenes and executable Python/native/Blender models","fixture pass; Manim renderer pending","Independent diagram renders and Blender renders are separate from Manim output.","Render representative scenes when an approved Manim CE runtime is available."),
 "deploy": ("scripts/Overgrowth-Lab.ps1; scripts/deploy_mod.py; tests/test_lab.py; .github/workflows/validate.yml","partially exercised","temporary-directory deployment, SHA comparisons and native harness","host passes; Windows pending","Steam discovery, real engine load, GTX 1650 and PowerShell require the target machine.","Capture build ID, N1–N9, frame times and logs."),
 "process": ("workspace/TASKS.json; workspace/EXECUTION-STATE.json; workspace/DECISIONS.md; reports/FINAL-HANDOVER.md","observed","Git history, structured tasks, roadmap, risks and assessment rubrics","static links and dependency DAG pass","Estimates reflect planned effort, not human performance.","Record actual evidence on the task when observed."),
 "rights": ("LICENSES.md; THIRD_PARTY_NOTICES.md; releases/White-Rim-v0.1.0.sha256; assets/README.md","private internal use","archive hashes matched all original package files","pass within project scope","Public redistribution approval is outstanding.","Keep third-party media and private documents out of public builds.")
}
def scope(line, phrase):
    p = phrase.lower()
    if any(t in p for t in ("licens","no paid","no public","unauthorized","destructive","original installation","public fork")):
        return "rights" if "destructive" not in p and "installation" not in p else "deploy"
    if line==3:return "process"
    if line in (6,13,18):return "native"
    if line in (9,12,22):return "repo"
    if line in (14,25,27):return "course"
    if line in (15,74):return "graph"
    if line in (16,57,71) or 59<=line<=69:return "research"
    if line in (17,77):return "engine"
    if line in (19,20,80):return "visual"
    if line==83:return "deploy"
    return "process"

def main():
    spec=(AUDIT/"specifications/PHASE-I.md").read_text().splitlines()
    rows=[]
    for line,text in enumerate(spec,1):
        if not text or (text.startswith("#") and not text.startswith("### C")):continue
        # Split at sentence and list boundaries, preserve decimal lesson IDs, URLs and filenames.
        clauses = re.split(r";\s*|(?<=[a-zA-Z)0-9])\.\s+(?=[A-Z])",text.removeprefix("- ").removeprefix("### "))
        for n,fragment in enumerate(clauses,1):
            if not fragment:continue
            mod=next((f"C{i:02}" for i,start in enumerate([29,32,35,37,39,41,43,45,47,49,51,53],1) if line in (start,start+1)),None)
            group=scope(line,fragment)
            paths,status,evidence,test,limit,action=SCOPES[group]
            if mod:
                paths=f"curriculum/modules/{mod}; curriculum/authored/{mod}.psv; labs/data/cases.json"
                status="authored and fixture-checked"; evidence="full lesson text, worked answer, runtime reference cases"; test="per-lesson case passed"
                limit="Native transfer and human assessment are separate."; action="Use the linked source and capstone acceptance sheet."
                if mod=="C02" and ("docs.h" in fragment or "Workbench" in fragment):
                    status="static and harness only";paths+="; tests/native/arena_harness.cpp";limit="Installed engine header output and UI observations pending."
                if mod in {"C04","C05","C06","C07","C08","C09","C10","C11","C12"} and ("Capstone" in fragment):
                    status="prototype / native gate open";paths+="; reports/NATIVE-SMOKE.md"
            rows.append([f"I-{line:02}.{n:02}",line,fragment,paths,BASE,status,evidence,test,limit,action])
    with (AUDIT/"REQUIREMENTS-TRACEABILITY.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n");w.writerow(["requirement_id","original_line","requirement_text","artifact_paths","audited_commit_sha","implementation_status","verification_evidence","test_result","known_limitation","corrective_action"]);w.writerows(rows)
    return len(rows)
if __name__=="__main__": print(main(), "source clauses")
