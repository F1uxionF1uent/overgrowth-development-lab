"""Deterministic, engine-independent experiments in game design and agent behavior."""
import heapq
from itertools import count
from statistics import median


def frontier(data):
    """Minimize traversal ticks and maximize collected tokens. Equal designs coexist."""
    routes = data["routes"]
    kept, removed = [], {}
    for name, ticks, tokens in routes:
        better = sorted(candidate for candidate, t, v in routes
                        if t <= ticks and v >= tokens and (t < ticks or v > tokens))
        if better:
            removed[name] = better
        else:
            kept.append(name)
    return {"frontier": sorted(kept), "dominated_by": removed}


def economy(data):
    wallet = data["initial"]
    earned = spent = 0
    history = []
    bought_at = None
    for tick in range(1, data["ticks"] + 1):
        income = data["income"] + (data["bonus"] if bought_at is not None else 0)
        wallet += income
        earned += income
        fee = min(wallet, data["fee"])
        wallet -= fee
        spent += fee
        if data["buy"] and bought_at is None and wallet >= data["price"]:
            bought_at = tick
            wallet -= data["price"]
            spent += data["price"]
        history.append(wallet)
    return {"wallet": history, "earned": earned, "spent": spent, "bought_at": bought_at}


def paired_playtest(data):
    gains, missing_a, missing_b = [], 0, 0
    for a, b in data["pairs"]:
        missing_a += a is None
        missing_b += b is None
        if a is not None and b is not None:
            gains.append(a - b)
    return {"paired": len(gains), "median_saved": median(gains) if gains else None,
            "improved": sum(g > 0 for g in gains), "tied": gains.count(0),
            "missing_A": missing_a, "missing_B": missing_b}


def jump_command(data):
    previous_keys = set()
    previous_ground = False
    last_ground = pending = None
    spent = False
    jumps = []
    buttons = set(data["jump_keys"])
    for tick, (ground, keys) in enumerate(data["samples"]):
        current = set(keys)
        if ground and not previous_ground:
            spent = False
        if ground:
            last_ground = tick
        if current & buttons and not previous_keys & buttons:
            pending = tick
        if pending is not None and tick - pending > data["buffer"]:
            pending = None
        if (pending is not None and not spent and last_ground is not None
                and tick - last_ground <= data["grace"]):
            jumps.append(tick)
            spent = True
            pending = None
        previous_ground, previous_keys = ground, current
    return {"jumps": jumps}


def camera_arm(data):
    length = data["start"]
    half = data["half_life"]
    if half <= 0 or min(length, data["desired"], data["margin"]) < 0:
        raise ValueError("camera distances must be nonnegative and half_life must be positive")
    lengths = []
    for dt, contact_distance in data["steps"]:
        if dt < 0:
            raise ValueError("negative simulation step")
        safe = data["desired"] if contact_distance is None else min(
            data["desired"], max(0, contact_distance - data["margin"]))
        if safe < length:
            length = safe
        else:
            length = safe + (length - safe) * 2 ** (-dt / half)
        lengths.append(round(length, 6))
    return {"lengths": lengths}


def ability_ledger(data):
    inventory = data["initial"]
    ready = 0
    seen = set()
    events = []
    for token, tick, action in data["events"]:
        if token in seen:
            events.append("duplicate")
            continue
        seen.add(token)
        if action == "pickup":
            if inventory < data["cap"]:
                inventory += 1
                events.append("stored")
            else:
                events.append("full")
        elif action == "cast":
            if tick < ready:
                events.append("cooldown")
            elif inventory < data["cost"]:
                events.append("insufficient")
            else:
                inventory -= data["cost"]
                ready = tick + data["delay"]
                events.append("cast")
        else:
            raise ValueError(f"unknown action {action}")
    return {"inventory": inventory, "ready_tick": ready, "events": events}


def avatar_contacts(data):
    contacted = set()
    events = []
    for tick, old, new in data["samples"]:
        if not data["start"] <= tick < data["start"] + data["active"]:
            continue
        low = min(old, new) if data["swept"] else new
        high = max(old, new) + data["width"] if data["swept"] else new + data["width"]
        for name, left, right in data["receivers"]:
            if name not in contacted and max(left, low) < min(right, high):
                events.append([tick, name])
                contacted.add(name)
    return {"contacts": events}


def cancel_window(data):
    first, end = data["window"]
    contact = data["contact"]
    advantage = None if contact is None else contact + data["stun"] - data["move_end"]
    if data["outcome"] == "hit" and contact is not None:
        for tick in range(max(first, contact), min(end, data["move_end"])):
            eligible = [p for p in data["presses"] if 0 <= tick - p <= data["ttl"]]
            if eligible:
                return {"press": max(eligible), "cancel_tick": tick, "base_advantage": advantage}
    return {"press": None, "cancel_tick": None, "base_advantage": advantage}


def encounter_calendar(data):
    capacity = data["capacity"]
    load = [0] * data["horizon"]
    starts = {}
    requests = sorted(data["requests"], key=lambda row: row[1])
    for name, earliest, duration, cost in requests:
        if min(duration, cost) <= 0 or earliest < 0:
            raise ValueError("requests require positive duration/cost and nonnegative time")
        starts[name] = None
        for start in range(earliest, len(load) - duration + 1):
            if all(amount + cost <= capacity for amount in load[start:start + duration]):
                starts[name] = start
                for tick in range(start, start + duration):
                    load[tick] += cost
                break
    return {"starts": starts, "load": load}


def fact_plan(data):
    initial, goals = frozenset(data["initial"]), set(data["goal"])
    actions = data["actions"]
    if any(a["cost"] < 0 for a in actions):
        raise ValueError("uniform-cost search requires nonnegative costs")
    seq = count()
    todo = [(0, next(seq), initial, [])]
    best = {initial: 0}
    while todo:
        cost, _, facts, path = heapq.heappop(todo)
        if cost != best[facts]:
            continue
        if goals <= facts:
            return {"cost": cost, "actions": path}
        for a in actions:
            if not set(a["need"]) <= facts:
                continue
            after = (facts - set(a["remove"])) | set(a["add"])
            total = cost + a["cost"]
            if total < best.get(after, float("inf")):
                best[after] = total
                heapq.heappush(todo, (total, next(seq), after, path + [a["name"]]))
    return {"cost": None, "actions": []}


def station_agents(data):
    stations = dict(data["stations"])
    taken, answer = set(), {}
    for name, position, energy, previous, visible in sorted(data["agents"], key=lambda row: (row[2], row[0])):
        seeking = energy <= 30 or (previous in {"seek", "search"} and energy < 60)
        candidates = [(abs(stations[s] - position), s) for s in visible
                      if s not in taken and abs(stations[s] - position) <= data["radius"]]
        if not seeking:
            choice, state, motion = None, "patrol", 0
        elif not candidates:
            choice, state, motion = None, "search", 0
        else:
            _, choice = min(candidates)
            state = "seek"
            taken.add(choice)
            delta = stations[choice] - position
            motion = max(-data["step"], min(data["step"], delta))
        answer[name] = {"state": state, "station": choice, "position": position + motion}
    return answer


def procedural_gate(data):
    train = data["train"]
    if not train or any(f < 0 or y not in (0, 1) for f, y in train):
        raise ValueError("need nonnegative bottleneck counts and binary labels")
    candidates = range(0, max(f for f, _ in train) + 2)
    threshold = min(candidates, key=lambda cut: (sum((f >= cut) != y for f, y in train), cut))
    report, evaluated, correct = {}, 0, 0
    for name, rows, start, actual in data["holdout"]:
        if not rows or not rows[0] or not 0 <= start < len(rows[0]) or any(len(r) != len(rows[0]) for r in rows):
            raise ValueError("each level requires a rectangular grid with valid entry")
        reachable = {start}
        forced = 0
        for row in rows:
            reachable = {c for p in reachable for c in (p - 1, p, p + 1)
                         if 0 <= c < len(row) and row[c] == "."}
            if not reachable:
                break
            forced += len(reachable) == 1
        if not reachable:
            report[name] = None
            continue
        predicted = int(forced >= threshold)
        report[name] = {"forced": forced, "hard": predicted}
        if actual is not None:
            evaluated += 1
            correct += predicted == actual
    return {"threshold": threshold, "levels": report, "evaluated": evaluated, "correct": correct}


EXPERIMENTS = {
    "U09.01": frontier, "U09.02": economy, "U09.03": paired_playtest,
    "U10.01": jump_command, "U10.02": camera_arm, "U10.03": ability_ledger,
    "U11.01": avatar_contacts, "U11.02": cancel_window, "U11.03": encounter_calendar,
    "U12.01": fact_plan, "U12.02": station_agents, "U12.03": procedural_gate,
}
