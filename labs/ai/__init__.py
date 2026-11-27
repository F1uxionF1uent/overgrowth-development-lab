"""Grid search, perception and decision models for fictional agents."""
from heapq import heappop, heappush
from math import cos, radians
from labs.mathematics import rounded
from labs.mathematics import vectors as v
from labs.physics import sweep
from labs.registry import lab

@lab("astar")
def astar(size, start, goal, blocked):
    origin, target = tuple(start), tuple(goal)
    walls = {tuple(x) for x in blocked}
    def allowed(p):
        return 0 <= p[0] < size[0] and 0 <= p[1] < size[1] and p not in walls
    if not allowed(origin) or not allowed(target):
        return {"cost": None, "path": []}
    best = {origin: 0}
    parents = {}
    queue = [(0, 0, origin)]
    while queue:
        _, g, p = heappop(queue)
        if g != best[p]:
            continue
        if p == target:
            path = [p]
            while path[-1] != origin:
                path.append(parents[path[-1]])
            return {"cost": g, "path": [list(cell) for cell in reversed(path)]}
        for delta in [(1,0), (0,1), (-1,0), (0,-1)]:
            neighbor = v.add(p, delta)
            if allowed(neighbor) and g+1 < best.get(neighbor, float("inf")):
                best[neighbor] = g+1
                parents[neighbor] = p
                h = sum(abs(t-c) for t,c in zip(target,neighbor,strict=True))
                heappush(queue, (g+1+h, g+1, neighbor))
    return {"cost": None, "path": []}

@lab("vision")
def vision(observer, facing, target, fov, radius, occluders):
    ray = v.sub(target, observer)
    distance = v.length(ray)
    angular = True if distance == 0 else v.dot(v.unit(facing),v.unit(ray)) >= cos(radians(fov/2)) - 1e-9
    if not angular or distance > radius:
        return {"visible": False, "reason": "angle" if not angular else "range"}
    for lo, hi in occluders:
        result = sweep(observer,ray,lo,hi)
        if result["hit"] and result["t"] < 1:
            return {"visible": False, "reason": "occluded"}
    return {"visible": True, "reason": "line-of-sight"}

@lab("awareness")
def awareness(samples, rise, fall, on, off):
    if not 0 <= off < on <= 1 or min(rise,fall) < 0:
        raise ValueError("invalid awareness parameters")
    value = 0.0
    alerted = False
    trace = []
    for dt, sight, hearing in samples:
        if dt < 0:
            raise ValueError("negative sample time")
        score = max(0, min(1, max(sight, hearing)))
        value = max(0, min(1, value + dt*(rise*score - fall*(1-score))))
        alerted = value >= (off if alerted else on) - 1e-9
        trace.append([round(value,6), "alert" if alerted else "observe"])
    return {"trace": trace}

@lab("utility")
def utility(weights, options, previous=None, margin=0.0):
    scores = {name: round(v.dot(weights, features), 6) for name, features in options.items()}
    best = min(scores,key=lambda name:(-scores[name],name))
    if previous in scores and scores[best] - scores[previous] <= margin + 1e-9:
        best = previous
    return {"scores": scores, "action": best}

@lab("behaviour")
def behaviour(mode, children):
    if mode not in ("sequence", "selector"):
        raise ValueError("expected sequence or selector")
    identity = "success" if mode == "sequence" else "failure"
    visited = []
    result = identity
    for name,status in children:
        if status not in ("success","failure","running"):
            raise ValueError("invalid child status")
        visited.append(name)
        if status != identity:
            result = status
            break
    return {"result": result, "visited": visited}

@lab("steering")
def steering(position, velocity, target, max_speed, slow_radius, acceleration, dt):
    if dt < 0 or max_speed < 0 or acceleration < 0 or slow_radius <= 0:
        raise ValueError("invalid steering constants")
    delta = v.sub(target,position)
    length = v.length(delta)
    target_v = v.scale(delta, max_speed/max(slow_radius,length))
    change = v.sub(target_v,velocity)
    step = v.scale(change, min(1,acceleration*dt/max(1e-9,v.length(change))))
    result = v.add(velocity,step)
    return {"velocity": rounded(result), "position": rounded(v.add(position,v.scale(result,dt)))}
