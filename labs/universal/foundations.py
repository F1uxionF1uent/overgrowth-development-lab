"""Twelve independent, deterministic experiments for the foundations curriculum."""
from collections import deque
from math import cos, exp, log2, radians, sin, sqrt
from struct import unpack


def route_tree(case):
    graph, start, goal = case["graph"], case["start"], case["goal"]
    pending = deque([start])
    parents = {start: None}
    inspected = 0
    while pending:
        node = pending.popleft()
        if node == goal:
            path = []
            while node is not None:
                path.append(node)
                node = parents[node]
            return {"path": path[::-1], "edges_scanned": inspected}
        for other in graph.get(node, []):
            inspected += 1
            if other not in parents:
                parents[other] = node
                pending.append(other)
    return {"path": [], "edges_scanned": inspected}


def compile_expression(case):
    code = []

    def emit(expr):
        if type(expr) is int:
            code.append(["const", expr])
            return
        op, left, right = expr
        if op not in ("+", "-", "*"):
            raise ValueError("Unknown binary operation")
        emit(left)
        emit(right)
        code.append([op])

    emit(case["expr"])
    stack = []
    peak = 0
    for op, *args in code:
        if op == "const":
            stack.append(args[0])
        else:
            right, left = stack.pop(), stack.pop()
            if op == "+":
                stack.append(left + right)
            elif op == "-":
                stack.append(left - right)
            else:
                stack.append(left * right)
        peak = max(peak, len(stack))
    return {"code": code, "result": stack[0], "peak": peak}


def ordered_receiver(case):
    expected = case["next"]
    pending = {}
    values = []
    acknowledgments = []
    for seq, value in case["packets"]:
        if seq >= expected:
            pending.setdefault(seq, value)
        while expected in pending:
            values.append(pending.pop(expected))
            expected += 1
        acknowledgments.append(expected)
    return {"values": values, "acks": acknowledgments, "pending": sorted(pending)}


def decode_command(case):
    payload = bytes.fromhex(case["hex"])
    if len(payload) != 3:
        return {"error": "length"}
    op, delta = unpack(">Bh", payload)
    if op not in (0, 1):
        return {"error": "opcode"}
    return {"kind": ["move", "rotate"][op], "delta": delta}


def integrate_components(case):
    positions = dict(case["positions"])
    velocities = case["velocities"]
    selected = sorted((set(positions) & set(velocities)) - set(case["frozen"]))
    for entity in selected:
        positions[entity] += case["ticks"] * velocities[entity]
    return {"selected": selected, "positions": positions}


def dirty_build(case):
    requirements = {key: set(values) for key, values in case["requires"].items()}
    for values in case["requires"].values():
        for value in values:
            requirements.setdefault(value, set())
    dirty = set(case["changed"])
    if not dirty <= requirements.keys():
        raise ValueError("Unregistered build input")
    built = set()
    order = []
    while len(built) < len(requirements):
        ready = sorted(key for key, values in requirements.items() if key not in built and values <= built)
        if not ready:
            return {"error": "cycle"}
        for key in ready:
            if key in dirty or dirty & requirements[key]:
                dirty.add(key)
                order.append(key)
        built.update(ready)
    return {"rebuild": order}


def project_segment(case):
    x, y = case["point"]
    ox, oy = case["origin"]
    angle = radians(case["degrees"])
    ux, uy = cos(angle), sin(angle)
    along = (x - ox) * ux + (y - oy) * uy
    length = case["length"]
    if length < 0:
        raise ValueError("Negative segment length")
    t = max(0, min(length, along))
    px, py = ox + t * ux, oy + t * uy
    return {"coordinate": round(t, 6), "nearest": [round(px, 6), round(py, 6)],
            "distance": round(sqrt((x - px) ** 2 + (y - py) ** 2), 6)}


def euler_decay(case):
    x0, rate, dt, steps = (case[key] for key in ("x0", "rate", "dt", "steps"))
    if rate < 0 or dt <= 0 or type(steps) is not int or steps < 0:
        raise ValueError("Use a nonnegative rate, positive step and nonnegative step count")
    x = x0
    for _ in range(steps):
        x += dt * (-rate * x)
    exact = x0 * exp(-rate * dt * steps)
    return {"approx": round(x, 6), "exact": round(exact, 6), "abs_error": round(abs(x - exact), 6)}


def branch_information(case):
    """Edges are distinct labeled choices of equal local probability; leaves terminate."""
    graph, start = case["graph"], case["start"]
    leaves = []
    def walk(node, prob, ancestors):
        if node in ancestors:
            raise ValueError("Expected a directed acyclic graph")
        children = graph.get(node, [])
        if not children:
            leaves.append((node, prob))
            return
        for child in children:
            walk(child, prob / len(children), ancestors | {node})
    walk(start, 1.0, set())
    goal = sum(p for node, p in leaves if node == case["goal"])
    h = -sum(p * log2(p) for _, p in leaves)
    return {"paths": len(leaves), "goal_probability": round(goal, 6), "path_entropy_bits": round(h, 6)}


def control_relation(case):
    actors, pads = set(case["actors"]), set(case["pads"])
    pairs = {tuple(pair) for pair in case["pairs"]}
    if any(a not in actors or p not in pads for a, p in pairs):
        raise ValueError("Relation outside its declared domain or codomain")
    assignments = {a: {p for actor, p in pairs if actor == a} for a in actors}
    return {"all_served": all(assignments.values()), "functional": all(len(v) <= 1 for v in assignments.values()),
            "shared_witness": sorted(p for p in pads if all(p in v for v in assignments.values()))}


def replay_language(case):
    table = {"idle": {"load": "ready"}, "ready": {"step": "ready", "pause": "paused", "save": "done"},
             "paused": {"resume": "ready"}, "done": {}}
    state = "idle"
    for index, token in enumerate(case["tokens"]):
        if token not in table[state]:
            return {"accept": False, "state": state, "error_at": index}
        state = table[state][token]
    return {"accept": state == "done", "state": state, "error_at": None if state == "done" else len(case["tokens"])}


def inventory_model(case):
    """Find a shortest witness that two one-shot requests oversell the initial stock."""
    stock = case["stock"]
    mode = case["mode"]
    if mode not in ("split", "atomic") or type(stock) is not int or stock < 0:
        raise ValueError("Invalid finite model")
    initial = (stock, "new", "new")
    queue = deque([(initial, [])])
    seen = {initial}
    while queue:
        (left, *stages), trace = queue.popleft()
        if left < 0:
            return {"safe": False, "trace": trace}
        for index, stage in enumerate(stages):
            if stage == "new" and left > 0:
                action = "read" if mode == "split" else "take"
                after = "checked" if mode == "split" else "done"
            elif stage == "checked":
                action, after = "take", "done"
            else:
                continue
            changed = list(stages)
            changed[index] = after
            successor = (left - (action == "take"), *changed)
            if successor not in seen:
                seen.add(successor)
                queue.append((successor, trace + [f"{'AB'[index]}.{action}"]))
    return {"safe": True, "trace": []}


EXPERIMENTS = {
    "U01.01": route_tree, "U01.02": compile_expression, "U01.03": ordered_receiver,
    "U02.01": decode_command, "U02.02": integrate_components, "U02.03": dirty_build,
    "U03.01": project_segment, "U03.02": euler_decay, "U03.03": branch_information,
    "U04.01": control_relation, "U04.02": replay_language, "U04.03": inventory_model,
}
