"""Abstract game-only timing, hit and resource rules."""
from labs.registry import lab

@lab("frames")
def frames(startup, active, recovery, tick, hits):
    if min(startup, recovery, tick) < 0 or active <= 0:
        raise ValueError("invalid attack timing")
    phase = "startup" if tick < startup else "active" if tick < startup+active else \
        "recovery" if tick < startup+active+recovery else "idle"
    unique = list(dict.fromkeys(target for frame, target in hits if startup <= frame < startup+active))
    return {"phase": phase, "unique_hits": unique, "total": startup+active+recovery}

@lab("combat-tradeoff")
def combat_tradeoff(options):
    scores = {}
    for name, chance, reward, loss in options:
        if not 0 <= chance <= 1:
            raise ValueError("probability out of range")
        scores[name] = round(chance*reward - (1-chance)*loss, 6)
    return {"expected": scores, "best": min(scores,key=lambda name:(-scores[name],name))}

@lab("buffer")
def buffer(events, open_frame, close_frame, lifetime):
    if close_frame < open_frame or lifetime < 0:
        raise ValueError("invalid window")
    # Half-open action window. If several events are eligible, newest wins.
    candidates = [(max(open_frame, time), -time, -order, action) for order, (time, action) in enumerate(events)
                  if max(open_frame, time) < close_frame and max(open_frame, time) <= time+lifetime]
    return {"at": None, "action": None} if not candidates else {
        "at": min(candidates)[0], "action": min(candidates)[3]}

@lab("defence")
def defence(hit_frame, guard_frame, parry_ticks, dodge_start, dodge_end, guard, cost):
    if parry_ticks < 0 or cost < 0 or dodge_end < dodge_start:
        raise ValueError("invalid defense configuration")
    if dodge_start <= hit_frame < dodge_end:
        outcome = "dodge"
    elif guard_frame <= hit_frame < guard_frame + parry_ticks:
        outcome = "parry"
    elif hit_frame >= guard_frame and guard >= cost:
        outcome = "block"
        guard -= cost
    else:
        outcome = "hit"
    return {"outcome": outcome, "guard_remaining": guard}

@lab("contact")
def contact(attack, hurt, already):
    result = []
    seen = set(already)
    for target, bounds in hurt:
        if target in seen:
            continue
        if all(a1 <= b2 and b1 <= a2 for (a1, a2), (b1, b2) in zip(attack,bounds,strict=True)):
            result.append(target)
            seen.add(target)
    return {"hits": result}

@lab("resources")
def resources(start, cap, changes):
    if not 0 <= start <= cap:
        raise ValueError("invalid initial resource amount")
    spent_actions = 0
    samples = [start]
    for delta in changes:
        if start + delta >= 0:
            start = min(cap, start + delta)
            spent_actions += delta < 0
        samples.append(start)
    return {"levels": samples, "actions": spent_actions}

@lab("engagement")
def engagement(queue, slots):
    if slots < 0:
        raise ValueError("negative slot count")
    eligible = sorted(queue,key=lambda entry: (entry[1], entry[0]))
    return {"granted": [name for name, _ in eligible[:slots]],
            "waiting": [name for name, _ in eligible[slots:]]}
