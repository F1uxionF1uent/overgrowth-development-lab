"""Engine-independent teaching experiments for character, world, VFX and story design."""
from collections import deque
from heapq import heappop, heappush
from math import atan2, cos, degrees, exp, hypot, sin, sqrt, acos


def uv_density(data):
    """Compare chart allocation in texels per metre for a square atlas."""
    resolution = data["resolution"]
    if resolution <= 0 or data["target"] <= 0:
        raise ValueError("positive resolution and density required")
    samples = {}
    below = []
    degenerate = []
    for name, world_area, uv_area in data["charts"]:
        if min(world_area, uv_area) < 0:
            raise ValueError("areas must be nonnegative")
        if world_area == 0 or uv_area == 0:
            degenerate.append(name)
            continue
        density = resolution * sqrt(uv_area / world_area)
        samples[name] = round(density, 3)
        if density < data["target"]:
            below.append(name)
    return {"texels_per_m": samples, "below_target": below, "degenerate": degenerate}


def arm_target(data):
    """Return one two-link planar IK solution, checked through FK."""
    a, b = data["lengths"]
    if min(a, b) <= 0:
        raise ValueError("positive bone lengths required")
    x, y = data["target"]
    distance = hypot(x, y)
    reachable = abs(a-b) <= distance <= a+b
    reach = max(abs(a-b), min(distance, a+b))
    elbow = acos(max(-1, min(1, (reach**2 - a*a - b*b) / (2*a*b))))
    axis = atan2(y, x) if distance else 0
    if reach == 0:
        shoulder = 0
    else:
        shoulder = axis - atan2(b*sin(elbow), a + b*cos(elbow))
    wrist = [round(a*cos(shoulder) + b*cos(shoulder+elbow), 4),
             round(a*sin(shoulder) + b*sin(shoulder+elbow), 4)]
    return {"reachable": reachable, "shoulder_deg": round(degrees(shoulder), 3),
            "elbow_deg": round(degrees(elbow), 3), "wrist": wrist}


def pose_match(data):
    """Rank two normalized capture features after enforcing the stance mask."""
    query, scales, weights = data["query"], data["scales"], data["weights"]
    if not (len(query) == len(scales) == len(weights)) or min(scales) <= 0 or min(weights) < 0:
        raise ValueError("consistent feature vectors and positive scales required")
    candidates = []
    for pose in data["poses"]:
        if pose["stance"] != data["stance"]:
            continue
        if len(pose["features"]) != len(query):
            raise ValueError("feature dimension mismatch")
        cost = sum(w*((p-q)/s)**2 for w,p,q,s in zip(weights,pose["features"],query,scales))
        candidates.append((cost, pose["id"]))
    if not candidates:
        return {"pose": None, "cost": None}
    cost, key = min(candidates)
    return {"pose": key, "cost": round(cost, 6)}


def traverse(data):
    """Find the shortest walk time among passageways meeting clear width."""
    if data["speed"] <= 0 or min(data["radius"], data["margin"]) < 0:
        raise ValueError("invalid actor metrics")
    minimum = 2*(data["radius"] + data["margin"])
    adjacent = {}
    for a, b, length, width in data["edges"]:
        if min(length,width) < 0:
            raise ValueError("invalid passage")
        if width >= minimum:
            adjacent.setdefault(a, []).append((b, length))
            adjacent.setdefault(b, []).append((a, length))
    queue = [(0, (data["start"],))]
    settled = set()
    while queue:
        distance, path = heappop(queue)
        node = path[-1]
        if node in settled:
            continue
        settled.add(node)
        if node == data["goal"]:
            return {"route": list(path), "seconds": round(distance/data["speed"], 3)}
        for target, length in sorted(adjacent.get(node, [])):
            if target not in settled:
                heappush(queue, (distance+length, path + (target,)))
    return {"route": [], "seconds": None}


def sightlines(data):
    """Test landmark visibility at viewpoints through vertical plan-view screens."""
    seen = {}
    for stop, x, y in data["stops"]:
        visible = []
        for key, lx, ly in data["landmarks"]:
            blocked = False
            for wall_x, low, high in data["screens"]:
                if low > high:
                    raise ValueError("inverted screen")
                if lx == x:
                    if wall_x == x and y != ly and max(y,ly) > low and min(y,ly) < high:
                        blocked = True
                    continue
                t = (wall_x-x)/(lx-x)
                if 0 < t < 1 and low <= y+t*(ly-y) <= high:
                    blocked = True
            if not blocked:
                visible.append(key)
        seen[stop] = visible
    return {"visible": seen, "first_sighting": {key: next((s for s, ids in seen.items() if key in ids), None)
                                                for key, _, _ in data["landmarks"]}}


def watershed(data):
    """Toy runoff, closed strip, simultaneous updates and deterministic tie-break."""
    heights, water = data["elevation"], list(data["rain"])
    if len(heights) != len(water) or min(water, default=0) < 0 or data["steps"] < 0:
        raise ValueError("invalid sampled landscape")
    for _ in range(data["steps"]):
        after = [0]*len(water)
        for i, amount in enumerate(water):
            downhill = [j for j in (i-1, i+1) if 0 <= j < len(water) and heights[j] < heights[i]]
            dest = min(downhill,key=lambda j:(heights[j],j)) if downhill else i
            after[dest] += amount
        water = after
    wet = [i for i, amount in enumerate(water) if amount > 0 and amount >= data["wet_min"]]
    return {"water": water, "wetland_cells": wet, "remaining": sum(water)}


def diffuse_patch(data):
    """Unit radiant source normal-incidence irradiance is scaled by pi for this exercise."""
    albedo = data["albedo_linear"]
    if not 0 <= albedo <= 1 or not -1 <= data["n_dot_l"] <= 1 or data["exposure"] < 0:
        raise ValueError("invalid diffuse or exposure input")
    linear = albedo * max(0, data["n_dot_l"]) * data["exposure"]
    clipped = min(1, linear)
    srgb = 12.92*clipped if clipped <= 0.0031308 else 1.055*clipped**(1/2.4)-0.055
    return {"radiance_scaled": round(linear, 6), "srgb8": int(255*srgb+0.5), "clipped": linear > 1}


def fog_layers(data):
    """Composite piecewise homogeneous slabs from camera to background."""
    t, scattered = 1.0, 0.0
    for extinction, length, source in data["layers"]:
        if min(extinction,length,source) < 0:
            raise ValueError("nonnegative homogeneous medium quantities required")
        local = exp(-extinction*length)
        scattered += t*(1-local)*source
        t *= local
    return {"transmission": round(t, 6), "pixel": round(scattered+t*data["background"],6)}


def scatter_budget(data):
    """Count resident bytes of unique used prototypes and transform records before realization."""
    prototypes = data["vertex_counts"]
    stride, record = data["bytes_per_vertex"], data["bytes_per_instance"]
    ids = data["instances"]
    if min(stride,record) <= 0 or min(prototypes.values(),default=0) < 0:
        raise ValueError("invalid memory model")
    missing = sorted(set(ids)-set(prototypes))
    if missing:
        return {"missing": missing, "shared_bytes": None, "expanded_bytes": None}
    return {"missing": [], "shared_bytes": sum(prototypes[k] for k in set(ids))*stride + len(ids)*record,
            "expanded_bytes": sum(prototypes[k] for k in ids)*stride}


def dialogue(data):
    """Replay a convergent branching conversation with explicit one-time effects."""
    node, trust, flags = "dock", 0, set()
    accepted = []
    for choice in data["choices"]:
        if node == "dock" and choice in ("promise","refuse"):
            node = "bridge"
            if choice == "promise":
                trust += 1
                flags.add("promised")
        elif node == "bridge" and choice == "return_token" and "promised" in flags:
            flags.add("kept")
            trust += 1
            node = "gate"
        elif node == "bridge" and choice == "leave":
            node = "gate"
        else:
            continue
        accepted.append(choice)
    ending = ("ally" if "kept" in flags else "visitor") if node == "gate" else None
    return {"scene": node, "trust": trust, "flags": sorted(flags), "ending": ending, "accepted": accepted}


def quest_search(data):
    """Reach a campaign flag set in the fewest actions, searching complete world states."""
    initial = frozenset(data["start"])
    goals = set(data["goal"])
    queue = deque([(initial, [])])
    seen = {initial}
    while queue:
        facts, trace = queue.popleft()
        if goals <= facts:
            return {"reachable": True, "witness": trace}
        for action in data["actions"]:
            if not set(action["need"]) <= facts:
                continue
            after = (facts - set(action["remove"])) | set(action["add"])
            if after not in seen:
                seen.add(after)
                queue.append((frozenset(after), trace+[action["id"]]))
    return {"reachable": False, "witness": []}


def storylets(data):
    """Schedule eligible storylets by author priority, actor intent and stable ID."""
    facts = set(data["facts"])
    performed = []
    for _ in range(data["budget"]):
        eligible = [s for s in data["beats"] if s["id"] not in performed and set(s["needs"]) <= facts
                    and s["motive"] in data["character_goals"].get(s["actor"], [])]
        if not eligible:
            break
        beat = min(eligible, key=lambda s: (-s["priority"], s["id"]))
        performed.append(beat["id"])
        facts.difference_update(beat.get("remove", []))
        facts.update(beat["adds"])
    return {"beats": performed, "facts": sorted(facts)}


EXPERIMENTS = {
    "U13.01": uv_density, "U13.02": arm_target, "U13.03": pose_match,
    "U14.01": traverse, "U14.02": sightlines, "U14.03": watershed,
    "U15.01": diffuse_patch, "U15.02": fog_layers, "U15.03": scatter_budget,
    "U16.01": dialogue, "U16.02": quest_search, "U16.03": storylets,
}
