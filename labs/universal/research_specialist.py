"""Isolated teaching experiments for quality, publishing, engines and research.

Inputs and expected outputs are recorded with each universal lesson. No engine,
network, external package, or player records are used.
"""
from collections import Counter, defaultdict, deque
from itertools import product
from math import ceil


def bounded_inventory(data):
    """Return the first failing action trace for the chosen model and finite domain."""
    capacity, start, depth = data["capacity"], data["start"], data["depth"]
    if capacity < 0 or not 0 <= start <= capacity or not 0 <= depth <= 6:
        raise ValueError("invalid finite state bounds")
    if len(data["deltas"]) > 5 or data["policy"] not in {"clamp", "upper-only"}:
        raise ValueError("unsupported model or input alphabet")
    checked = 0
    for length in range(depth + 1):
        for trace in product(data["deltas"], repeat=length):
            checked += 1
            balance = start
            for delta in trace:
                balance = min(capacity, balance + delta)
                if data["policy"] == "clamp":
                    balance = max(0, balance)
            if not 0 <= balance <= capacity:
                return {"tested": checked, "witness": list(trace)}
    return {"tested": checked, "witness": None}


def frame_profile(data):
    """Nearest-rank tails for post-warmup frames and retained heap change."""
    frames = data["frames"]
    warmup = data["warmup"]
    if not 0 <= warmup <= len(frames):
        raise ValueError("warmup outside the capture")
    sample = frames[warmup:]
    if not sample:
        return {"count": 0, "p50": None, "p95": None, "misses": 0,
                "larger_stage_p95": None, "heap_delta": None}
    def rank(key, p):
        return sorted(frame[key] for frame in sample)[ceil(len(sample) * p) - 1]
    cpu, gpu = rank("cpu", .95), rank("gpu", .95)
    return {"count": len(sample), "p50": rank("present", .50), "p95": rank("present", .95),
            "misses": sum(frame["present"] > data["budget"] for frame in sample),
            "larger_stage_p95": "tie" if cpu == gpu else "cpu" if cpu > gpu else "gpu",
            "heap_delta": sample[-1]["heap"] - sample[0]["heap"]}


def release_gate(data):
    """A project's explicit release policy for one immutable build."""
    blockers = []
    if data["crash_builds"] and any(b != data["symbol_build"] for b in data["crash_builds"]):
        blockers.append("symbol-mismatch")
    if data["crash_builds"]:
        blockers.append("unresolved-crash")
    for task in data["required_tasks"]:
        observations = [o for o in data["observations"]
                        if o["task"] == task and o["build"] == data["candidate"]]
        if not observations:
            blockers.append("missing:" + task)
        elif not all(o["pass"] is True for o in observations):
            blockers.append("failed:" + task)
    if data["rollback_build"] in (None, data["candidate"]):
        blockers.append("no-distinct-rollback")
    return {"decision": "hold" if blockers else "candidate", "blockers": sorted(blockers)}


def asset_review(data):
    """Apply a finite studio policy to recorded grants, never infer a right."""
    accepted, held = [], {}
    for asset in data["assets"]:
        gaps = []
        if not asset.get("evidence"):
            gaps.append("evidence")
        if asset.get("redistribution") is not True:
            gaps.append("redistribution")
        if data["commercial"] and asset.get("commercial") is not True:
            gaps.append("commercial")
        if asset.get("notice_required") is None:
            gaps.append("notice-status")
        elif asset["notice_required"] and not asset.get("notice_in_bundle"):
            gaps.append("notice")
        if gaps:
            held[asset["id"]] = sorted(gaps)
        else:
            accepted.append(asset["id"])
    return {"ready": sorted(accepted), "review": held}


def release_economics(data):
    """Break-even with project-supplied net cents and integer refund counts."""
    revenue = 0
    for cohort in data["cohorts"]:
        sold, refunded, net = cohort["sold"], cohort["refunded"], cohort["net_cents"]
        if not 0 <= refunded <= sold or net < 0:
            raise ValueError("inconsistent sales cohort")
        revenue += (sold - refunded) * net
    margin = data["additional_copy_net_cents"]
    gap = max(0, data["fixed_cents"] - revenue)
    extra = (gap + margin - 1) // margin if margin > 0 else None
    if gap == 0:
        extra = 0
    return {"receipts_cents": revenue, "surplus_cents": revenue - data["fixed_cents"],
            "extra_copies": extra}


def feedback_retention(data):
    """Aggregate an opt-in research sample using only project-declared categories."""
    counts = Counter()
    discarded = Counter()
    for record in data["events"]:
        if not record.get("opt_in", False):
            discarded["opt-out"] += 1
        elif not 0 <= data["day"] - record["day"] < data["ttl_days"]:
            discarded["outside-window"] += 1
        elif record["category"] not in data["allowed"]:
            discarded["unknown-category"] += 1
        else:
            counts[record["category"]] += 1
    return {"counts": dict(sorted(counts.items())), "discarded": dict(sorted(discarded.items()))}


def portable_counter(data):
    """Compare callback and component adapters of a tiny counter contract."""
    limit = data["limit"]
    if limit < 0:
        raise ValueError("invalid capacity")
    def step(previous, command):
        if command == "reset":
            return 0
        return min(limit, max(0, previous + command))
    class CounterActor:
        def __init__(self):
            self.count = 0
        def receive(self, command):
            self.count = step(self.count, command)
    actor = CounterActor()
    component = {"count": 0}
    callback_trace, system_trace = [], []
    for command in data["events"]:
        actor.receive(command)
        component["count"] = step(component["count"], command)
        callback_trace.append(actor.count)
        system_trace.append(component["count"])
    return {"trace": callback_trace, "agree": callback_trace == system_trace}


def asset_rebuild(data):
    """Invalidate transitive dependants, then schedule just the affected subset."""
    deps = {node: set(prior) for node, prior in data["dependencies"].items()}
    if any(p not in deps for prior in deps.values() for p in prior):
        raise ValueError("unknown prerequisite")
    consumers = defaultdict(set)
    for node, prior in deps.items():
        for p in prior:
            consumers[p].add(node)
    changed = set(data["changed"])
    if not changed <= deps.keys():
        raise ValueError("unknown changed input")
    todo = deque(sorted(changed))
    while todo:
        node = todo.popleft()
        for consumer in sorted(consumers[node] - changed):
            changed.add(consumer)
            todo.append(consumer)
    remaining = set(changed)
    layers = []
    while remaining:
        ready = sorted(node for node in remaining if not deps[node] & remaining)
        if not ready:
            return {"layers": layers, "blocked": sorted(remaining)}
        layers.append(ready)
        remaining.difference_update(ready)
    return {"layers": layers, "blocked": []}


def engine_evidence(data):
    """Three-valued hard-constraint review; unknown never becomes a measured zero."""
    result = {}
    for name, evidence in data["options"].items():
        rejected = sorted(k for k in data["required"] if evidence.get(k) == "no")
        missing = sorted(k for k in data["required"] if evidence.get(k) not in {"yes", "no"})
        status = "ineligible" if rejected else "measure" if missing else "eligible"
        result[name] = {"status": status, "failed": rejected, "unknown": missing}
    return result


def ray_composite(data):
    """Front-to-back compositing of scalar, linear radiance and opacity."""
    transmittance = 1.0
    radiance = 0.0
    for opacity, color in data["samples"]:
        if not 0 <= opacity <= 1:
            raise ValueError("opacity outside [0,1]")
        radiance += transmittance * opacity * color
        transmittance *= 1 - opacity
    radiance += transmittance * data["background"]
    return {"radiance": round(radiance, 6), "transmittance": round(transmittance, 6)}


def generator_bandit(data):
    """Estimate per-generator reward, then evaluate a frozen arm on held-out seeds."""
    total, count = Counter(), Counter()
    def reward(trial):
        return trial["novelty"] if trial["solvable"] else 0
    for trial in data["training"]:
        total[trial["arm"]] += reward(trial)
        count[trial["arm"]] += 1
    if not count:
        return {"chosen": None, "heldout_count": 0, "mean_reward": None, "failures": 0}
    chosen = min(count, key=lambda a: (-total[a] / count[a], a))
    sample = [t for t in data["heldout"] if t["arm"] == chosen]
    return {"chosen": chosen, "heldout_count": len(sample),
            "mean_reward": round(sum(map(reward, sample)) / len(sample), 6) if sample else None,
            "failures": sum(not t["solvable"] for t in sample)}


def ui_contract(data):
    """Validate a bounded, serializable command surface and keyboard equivalence."""
    errors, ids = [], set()
    def visit(node):
        ident, kind = node["id"], node["kind"]
        if ident in ids:
            errors.append(ident + ":duplicate")
        ids.add(ident)
        if kind not in {"group", "text", "button", "slider"}:
            errors.append(ident + ":kind")
        if kind in {"button", "slider"}:
            if node.get("action") not in data["actions"]:
                errors.append(ident + ":action")
            if not node.get("label", "").strip():
                errors.append(ident + ":label")
            if not node.get("keyboard", False):
                errors.append(ident + ":keyboard")
        if kind != "group" and node.get("children"):
            errors.append(ident + ":children")
        for child in node.get("children", []):
            visit(child)
    visit(data["root"])
    return {"valid": not errors, "errors": sorted(errors)}


EXPERIMENTS = {
    "U21.01": bounded_inventory, "U21.02": frame_profile, "U21.03": release_gate,
    "U22.01": asset_review, "U22.02": release_economics, "U22.03": feedback_retention,
    "U23.01": portable_counter, "U23.02": asset_rebuild, "U23.03": engine_evidence,
    "U24.01": ray_composite, "U24.02": generator_bandit, "U24.03": ui_contract,
}
