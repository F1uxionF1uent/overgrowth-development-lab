"""Native package audits and isolated engine models."""
import json
from pathlib import Path, PurePosixPath
from statistics import median
from math import ceil
from labs.registry import lab

ROOT = Path(__file__).resolve().parents[2]

@lab("resolve")
def resolve(path, mods, core, overload=()):
    matches = [name for name, files in mods.items() if path in files]
    existing = path in core
    allowed = set(overload)
    return {"winner": matches[0] if matches else "core" if existing else None,
            "collision": len(matches) > 1 or bool(matches) and existing and path not in allowed,
            "matches": matches}

@lab("asset-graph")
def asset_graph(root, edges, available):
    reached = set()
    stack = [root]
    adjacency = {}
    for origin, target in edges:
        adjacency.setdefault(origin, []).append(target)
    while stack:
        node = stack.pop()
        if node not in reached:
            reached.add(node)
            stack.extend(adjacency.get(node, []))
    return {"closure": sorted(reached), "missing": sorted(reached - set(available))}

@lab("source-audit")
def source_audit(ids):
    with (ROOT / "engineering/source-analysis/anchors.json").open(encoding="utf-8") as file:
        evidence = {item["id"]: item for item in json.load(file)}
    found = [key for key in ids if key in evidence and evidence[key]["mode"] == "static"]
    return {"found": found, "unknown": [key for key in ids if key not in evidence]}

@lab("ownership")
def ownership(operations):
    slots, next_gen = {}, {}
    stale = 0
    decisions = []
    for operation, identifier, generation in operations:
        if operation == "create" and identifier not in slots:
            next_gen[identifier] = next_gen.get(identifier, 0)+1
            slots[identifier] = next_gen[identifier]
            decisions.append(slots[identifier])
        elif operation == "delete" and slots.get(identifier) == generation and identifier in slots:
            del slots[identifier]
        elif operation == "read":
            present = identifier in slots and slots[identifier] == generation
            stale += not present
            decisions.append(present)
    return {"trace": decisions, "stale": stale, "live": len(slots)}

@lab("drill")
def drill(events):
    # Isolated reference model. Events are (interact, outside, near-A, near-B, reset).
    trace = []
    state = "ready"
    for key, outside, at_a, at_b, reset in events:
        if reset:
            state = "ready"
        elif state == "ready" and key:
            state = "a"
        elif state in ("a", "b"):
            if outside:
                state = "lost"
            elif key and state == "a" and at_a:
                state = "b"
            elif key and state == "b" and at_b:
                state = "won"
        trace.append(state)
    return {"trace": trace, "terminal": state}

@lab("frame-budget")
def frame_budget(samples, budget):
    if not samples or min(samples) < 0 or budget <= 0:
        raise ValueError("frame samples and budget must be valid")
    ordered = sorted(samples)
    p95 = ordered[ceil(0.95 * len(ordered))-1]
    return {"p50_ms": median(ordered), "p95_ms": p95, "outliers": sum(t > budget for t in samples),
            "pass": p95 <= budget}

@lab("package-path")
def package_path(paths, root="Data"):
    accepted, rejected = [], []
    for item in paths:
        normalized = PurePosixPath(item)
        safe = (bool(normalized.parts) and normalized.parts[0] == root
                and ".." not in normalized.parts and "\\" not in item
                and "." not in item.split("/") and ":" not in item and len(normalized.parts) > 1
                and str(normalized) == item)
        (accepted if safe else rejected).append(item)
    return {"accepted": accepted, "rejected": rejected}

@lab("assertions")
def assertions(cases):
    discrepancies = [name for name, observed, expected in cases if observed != expected]
    return {"count": len(cases), "failed": discrepancies, "pass": len(cases) - len(discrepancies)}
