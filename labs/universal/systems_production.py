"""Deterministic teaching models for UX, multiplayer, content tools and production."""
from collections import deque
from fractions import Fraction
from itertools import combinations
from math import ceil, cos, pi, sin
from statistics import median


def focus_routes(case):
    """Find shortest keypress paths in the active menu state; disabled nodes are skipped."""
    links = case["links"]
    start = case["start"]
    disabled = set(case.get("disabled", []))
    paths = {}
    queue = deque([(start, [start])]) if start not in disabled else deque()
    while queue:
        node, path = queue.popleft()
        if node in paths:
            continue
        paths[node] = path
        for target in links.get(node, []):
            if target not in paths and target not in disabled:
                queue.append((target, path + [target]))
    return {target: paths.get(target) for target in case["goals"]}


def frame_feedback(case):
    """Use one integer clock. Completion exactly at a display boundary is eligible."""
    tick, display = case["tick_ms"], case["display_ms"]
    if min(tick, display) <= 0 or not case["events_ms"]:
        raise ValueError("positive periods and at least one event required")
    def up(time, period):
        return -(-time // period) * period
    times = []
    for event in case["events_ms"]:
        sample = up(event, tick)
        ready = sample + case["work_ms"]
        shown = up(ready, display) + case["queue_frames"] * display
        times.append(shown - event)
    p95 = sorted(times)[ceil(0.95 * len(times)) - 1]
    return {"latencies_ms": times, "median_ms": median(times), "p95_ms": p95}


def cue_mix(case):
    """Aggregate point-source gains and a sample-clock, bar-aligned music transition."""
    radius = case["reference_m"]
    if radius <= 0 or case["bpm"] <= 0 or case["beats_per_bar"] <= 0:
        raise ValueError("positive reference distance and musical periods required")
    gain = radius / max(radius, case["distance_m"])
    pan = min(1, max(-1, case["pan"]))
    angle = (pan + 1) * pi / 4
    period = Fraction(60000 * case["beats_per_bar"], case["bpm"])
    bar = ceil(Fraction(case["event_ms"]) / period) * period
    return {"left": round(gain * cos(angle), 4), "right": round(gain * sin(angle), 4),
            "transition_ms": round(float(bar), 4)}


def reconcile(case):
    """Reapply unacknowledged local commands after an authoritative position/sequence pair."""
    ack = case["ack"]
    pending = {}
    for seq, step in case["commands"]:
        if seq > ack and seq not in pending:
            pending[seq] = step
    position = case["authoritative_x"]
    trace = []
    for seq, step in sorted(pending.items()):
        bounded = max(-1, min(1, step))
        position = min(case["max_x"], max(0, position + bounded))
        trace.append([seq, position])
    return {"predicted_x": position, "replay": trace}


def timelines(case):
    """Interpolate a remote display track and replay a separate deterministic input track."""
    target = case["now_ms"] - case["buffer_ms"]
    samples = sorted(case["samples"])
    if not samples or len({t for t, _ in samples}) != len(samples):
        raise ValueError("need snapshots with distinct timestamps")
    if target <= samples[0][0]:
        remote = samples[0][1]
    elif target >= samples[-1][0]:
        remote = samples[-1][1]
    else:
        for (t0, p0), (t1, p1) in zip(samples, samples[1:]):
            if t0 <= target <= t1:
                remote = p0 + (target - t0) * (p1 - p0) / (t1 - t0)
                break
    predicted = case["predicted"]
    corrected = list(predicted)
    for key, value in case["confirmed"].items():
        idx = int(key)
        if not 0 <= idx < len(corrected):
            raise ValueError("confirmation outside history")
        corrected[idx] = value
    mismatch = next((i for i, pair in enumerate(zip(predicted, corrected)) if pair[0] != pair[1]), len(predicted))
    # At the first incorrect tick restore the prior checkpoint, then replay that suffix.
    checkpoints = [case["start_x"]]
    for step in predicted:
        checkpoints.append(max(0, checkpoints[-1] + step))
    position = checkpoints[mismatch]
    for step in corrected[mismatch:]:
        position = max(0, position + step)
    return {"remote_x": round(remote, 4), "corrected_x": position, "rewound_ticks": len(predicted) - mismatch}


def match_receipts(case):
    """Pair compatible tickets FIFO, admit one server settlement for each formed pair."""
    waiting, pairs = [], {}
    admitted = set()
    for player, region, rating in case["tickets"]:
        if player in admitted:
            continue
        admitted.add(player)
        found = next((i for i, (_, r, s) in enumerate(waiting)
                      if r == region and abs(rating - s) <= case["max_gap"]), None)
        if found is None:
            waiting.append((player, region, rating))
        else:
            other = waiting.pop(found)[0]
            pairs[f"m{len(pairs) + 1}"] = [other, player]
    ratings = {player: 0 for player, _, _ in case["tickets"]}
    settled, verdicts = set(), []
    version = case["version"]
    for match, winner, expected in case["receipts"]:
        if match not in pairs or winner not in pairs[match]:
            verdicts.append("invalid")
        elif match in settled:
            verdicts.append("duplicate")
        elif expected != version:
            verdicts.append("conflict")
        else:
            ratings[winner] += 1
            version += 1
            settled.add(match)
            verdicts.append("accepted")
    return {"pairs": pairs, "waiting": [p for p, _, _ in waiting], "points": ratings,
            "version": version, "verdicts": verdicts}


def undo_groups(case):
    """A multi-field edit enters history only if every field is inside its inclusive bounds."""
    state = dict(case["initial"])
    past, future, trace = [], [], []
    for action in case["operations"]:
        op = action[0]
        if op == "edit":
            patch = action[1]
            valid = all(k in state and case["bounds"][k][0] <= v <= case["bounds"][k][1]
                        for k, v in patch.items())
            if not valid:
                trace.append("invalid")
                continue
            updated = {**state, **patch}
            if updated == state:
                trace.append("same")
                continue
            past.append(state)
            state = updated
            future.clear()
        elif op == "undo" and past:
            future.append(state)
            state = past.pop()
        elif op == "redo" and future:
            past.append(state)
            state = future.pop()
        elif op in {"undo", "redo"}:
            trace.append("empty")
            continue
        else:
            raise ValueError(f"unknown action {op}")
        trace.append(op)
    return {"state": state, "undo_depth": len(past), "redo_depth": len(future), "trace": trace}


def rebuild(case):
    """Traverse artifact dependencies; order-only edges enforce sequence without invalidation."""
    graph = case["nodes"]
    changed = set(case["changed"])
    visiting, finished, dirty = set(), set(), set()
    order = []
    def visit(node):
        if node in visiting:
            raise ValueError("cycle in the content graph")
        if node in finished:
            return
        visiting.add(node)
        spec = graph[node]
        inputs = spec.get("inputs", [])
        for dep in sorted(set(inputs + spec.get("order_only", []))):
            visit(dep)
        if node in changed or dirty.intersection(inputs):
            dirty.add(node)
            if spec.get("generated"):
                order.append(node)
        visiting.remove(node)
        finished.add(node)
    for target in case["targets"]:
        visit(target)
    return {"rebuild": order, "dirty_inputs": sorted(dirty - set(order))}


def typed_graph(case):
    """Type-check and evaluate a small acyclic visual-script/DSL instruction list."""
    values, types = {}, {}
    signatures = {"add": (["num", "num"], "num", lambda a, b: a + b),
                  "less": (["num", "num"], "bool", lambda a, b: a < b),
                  "choose": (["bool", "num", "num"], "num", lambda cond, a, b: a if cond else b)}
    if case.get("sdk") == 1 and "scale2" in case.get("plugins", []):
        signatures["scale2"] = (["num"], "num", lambda a: 2 * a)
    for node, op, args in case["program"]:
        if node in values:
            return {"error": "duplicate", "node": node}
        if op == "literal" and len(args) == 1 and type(args[0]) in (int, float, bool):
            types[node] = "bool" if type(args[0]) is bool else "num"
            values[node] = args[0]
            continue
        if op not in signatures:
            return {"error": "operation", "node": node}
        signature, result_type, run = signatures[op]
        if any(arg not in values for arg in args):
            return {"error": "reference", "node": node}
        if [types[arg] for arg in args] != signature:
            return {"error": "type", "node": node}
        types[node], values[node] = result_type, run(*(values[arg] for arg in args))
    out = case["output"]
    if out not in values:
        return {"error": "reference", "node": out}
    return {"value": values[out], "type": types[out]}


def critical_path(case):
    """PERT means and earliest finishes with unlimited parallel capacity; preserve an explicit tie-break."""
    tasks = case["tasks"]
    finish, paths, visiting = {}, {}, set()
    costs = Fraction(0)
    def visit(name):
        nonlocal costs
        if name in finish:
            return
        if name in visiting:
            raise ValueError("dependency cycle")
        visiting.add(name)
        task = tasks[name]
        deps = task["deps"]
        for dep in deps:
            visit(dep)
        a, m, b = task["days"]
        if not 0 <= a <= m <= b:
            raise ValueError("duration estimates must be ordered")
        mean = Fraction(a + 4 * m + b, 6)
        parent = min(deps, key=lambda key: (-finish[key], key)) if deps else None
        finish[name] = (finish[parent] if parent is not None else 0) + mean
        paths[name] = (paths[parent] if parent is not None else []) + [name]
        costs += mean * task["rate"]
        visiting.remove(name)
    for name in tasks:
        visit(name)
    if not finish:
        return {"chain": [], "finish_days": 0, "cost": 0}
    last = min(finish, key=lambda key: (-finish[key], key))
    return {"chain": paths[last], "finish_days": round(float(finish[last]), 4), "cost": round(float(costs), 2)}


def flow(case):
    """Measure completed and in-flight work on an inclusive observation window."""
    left, right = case["window"]
    if left > right:
        raise ValueError("inverted observation window")
    completed, age = [], {}
    for name, start, end in case["work"]:
        if end is not None and end < start:
            raise ValueError("finish precedes start")
        if end is not None and left <= end <= right:
            completed.append(end - start)
        if start <= right and (end is None or right < end):
            age[name] = right - start
    peak = max((sum(start <= t and (end is None or t < end) for _, start, end in case["work"])
                for t in [left, right] + [s for _, s, _ in case["work"] if left <= s <= right]), default=0)
    return {"throughput": len(completed), "median_cycle": median(completed) if completed else None,
            "age": age, "peak_wip": peak, "breach": peak > case["limit"]}


def release_slice(case):
    """Select the best feasible discrete slice under reserve, dependencies and mandatory commitments."""
    items = case["items"]
    ids = sorted(items)
    required = set(case["must"])
    scored = []
    for size in range(len(ids) + 1):
        for group in combinations(ids, size):
            chosen = set(group)
            if not required <= chosen or any(not set(items[x]["deps"]) <= chosen for x in chosen):
                continue
            spend = sum(items[x]["cost"] + items[x]["reserve"] for x in chosen)
            if spend <= case["budget"]:
                score = sum(items[x]["value"] for x in chosen)
                scored.append((-score, spend, group))
    if not scored:
        return {"feasible": False}
    benefit, cost, group = min(scored)
    return {"feasible": True, "keep": list(group), "cut": sorted(set(ids) - set(group)),
            "value": -benefit, "cost_with_reserve": cost, "headroom": case["budget"] - cost}


EXPERIMENTS = {
    "U17.01": focus_routes, "U17.02": frame_feedback, "U17.03": cue_mix,
    "U18.01": reconcile, "U18.02": timelines, "U18.03": match_receipts,
    "U19.01": undo_groups, "U19.02": rebuild, "U19.03": typed_graph,
    "U20.01": critical_path, "U20.02": flow, "U20.03": release_slice,
}
