"""Run one or all independent universal experiments from the repository."""
import argparse
import json
from pathlib import Path
from . import foundations, engine_math, play_design, art_world, systems_production, research_specialist

ROOT = Path(__file__).resolve().parents[2]
EXPERIMENTS = {}
for module in (foundations, engine_math, play_design, art_world, systems_production, research_specialist):
    overlap = EXPERIMENTS.keys() & module.EXPERIMENTS.keys()
    if overlap:
        raise ValueError(f"duplicate universal experiments {overlap}")
    EXPERIMENTS.update(module.EXPERIMENTS)

def lessons():
    return {r["id"]: r for p in sorted((ROOT/"curriculum/universal/data").glob("*.json"))
            for r in json.loads(p.read_text(encoding="utf-8"))}

def verify(key, record):
    for case in record["cases"]:
        actual = EXPERIMENTS[key](case["input"])
        if actual != case["expect"]:
            raise ValueError(f"{key}: expected {case['expect']}, observed {actual}")
    return len(record["cases"])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("lesson", nargs="?")
    p.add_argument("--data",help="JSON value to substitute for the first example")
    a=p.parse_args()
    items=lessons()
    if a.lesson:
        if a.lesson not in items:p.error("unknown universal lesson")
        case=json.loads(a.data) if a.data else items[a.lesson]["cases"][0]["input"]
        print(json.dumps(EXPERIMENTS[a.lesson](case),ensure_ascii=False,indent=2))
    else:
        if set(items)!=set(EXPERIMENTS):raise ValueError("experiment coverage mismatch")
        cases=sum(verify(key, item) for key,item in items.items())
        print(f"PASS {len(items)} universal experiments and {cases} independent case expectations")
if __name__=="__main__":main()
