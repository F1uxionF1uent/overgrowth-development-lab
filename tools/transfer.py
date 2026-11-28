"""Run independently keyed transfer exercises for the applied curriculum."""
import argparse
import json
from pathlib import Path

from labs.run import load_cases, run_fixture

ROOT = Path(__file__).resolve().parents[1]

def transfers():
    rows = {}
    for line in (ROOT/"curriculum/applied-transfer.psv").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            key, changes, expect, reason = line.split("|")
            rows[key] = {"changes":json.loads(changes),"expect":json.loads(expect),"reason":reason}
    return rows

def run(lesson, case, boundary):
    actual = run_fixture(case, {**case["input"], **boundary["changes"]})
    for key, expected in boundary["expect"].items():
        if actual.get(key) != expected or key not in actual:
            raise ValueError(f"{lesson} {key}: expected {expected}, observed {actual}")
    return actual

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lesson",nargs="?")
    args=parser.parse_args()
    cases, boundaries = load_cases(),transfers()
    selected = [args.lesson] if args.lesson else list(cases)
    errors = []
    for key in selected:
        try:
            observed=run(key,cases[key],boundaries[cases[key]["lab"]])
            if args.lesson:print(json.dumps(observed,ensure_ascii=False,indent=2))
        except (ValueError,KeyError,IndexError) as exc:
            errors.append(str(exc))
    if errors:raise SystemExit("\n".join(errors))
    print(f"PASS {len(selected)} applied transfers")
