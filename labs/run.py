"""Run an authored lesson fixture or experiment with replacement JSON parameters."""
import argparse
import json
from pathlib import Path

from labs import ai, animation, combat, engine, graphics, mathematics, physics, project, tactics
from labs.engine import camera
from labs.registry import REGISTRY

ROOT = Path(__file__).resolve().parents[1]

def load_cases():
    return json.loads((ROOT / "labs/data/cases.json").read_text(encoding="utf-8"))

def run_fixture(case, data=None):
    return REGISTRY[case["lab"]](**(case["input"] if data is None else data))

def verify_cases(cases):
    issues = []
    for key, case in cases.items():
        try:
            actual = run_fixture(case)
        except (ValueError, IndexError, KeyError, TypeError, ArithmeticError) as error:
            issues.append(f"{key}: {error}")
            continue
        for field, expected in case["expect"].items():
            if field not in actual or actual[field] != expected:
                issues.append(f"{key}.{field}: expected {expected!r}, got {actual.get(field)!r}")
    return issues

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", nargs="?", help="Cxx.yy lesson ID")
    parser.add_argument("--data", help="Replacement JSON object for this case")
    parser.add_argument("--list", action="store_true", help="Print all labs and case mappings")
    parser.add_argument("--verify", action="store_true", help="Run all authored reference fixtures")
    args = parser.parse_args()
    cases = load_cases()
    if args.list:
        for key, value in cases.items():
            print(key, value["lab"])
    elif args.verify:
        failures = verify_cases(cases)
        if failures:
            raise SystemExit("\n".join(failures))
        print(f"PASS: {len(cases)} lesson fixtures on {len({item['lab'] for item in cases.values()})} experiment types")
    elif args.case in cases:
        print(json.dumps(run_fixture(cases[args.case], json.loads(args.data) if args.data else None), ensure_ascii=False, indent=2))
    else:
        parser.error("give a known lesson ID, --list, or --verify")

if __name__ == "__main__":
    main()
