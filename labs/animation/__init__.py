"""Offline rig and animation experiments."""
from labs.mathematics import lerp, rounded
from labs.registry import lab

@lab("skin")
def skin(point, offsets, weights):
    if len(offsets) != len(weights) or any(w < 0 for w in weights) or sum(weights) == 0:
        raise ValueError("requires positive total influence and matching arrays")
    total = sum(weights)
    result = [coord + sum(weight*offset[axis] for offset,weight in zip(offsets,weights,strict=True))/total
              for axis, coord in enumerate(point)]
    return {"point": rounded(result), "total_before_normalization": total}

@lab("blend")
def blend(a, b, mix, mask):
    if not 0 <= mix <= 1 or any(not 0 <= w <= 1 for w in mask):
        raise ValueError("mix and mask must lie in [0,1]")
    alpha = [mix*weight for weight in mask]
    return {"pose": rounded(lerp([x], [y], w)[0] for x,y,w in zip(a,b,alpha,strict=True))}

@lab("clip-events")
def clip_events(old, new, duration, markers):
    if duration <= 0 or not 0 <= old <= new or any(not 0 <= mark < duration for mark,_ in markers):
        raise ValueError("bad clip interval or marker")
    occurrences = [(loop * duration + mark, label)
                   for loop in range(int(old//duration),int(new//duration)+1)
                   for mark,label in markers if old < loop*duration+mark <= new]
    return {"events": [event[1] for event in sorted(occurrences)], "phase": round(new%duration,6)}

@lab("uv-footprint")
def uv_footprint(islands, size, margin):
    if size <= 0 or margin < 0:
        raise ValueError("invalid texel grid")
    overlaps = []
    for i,(left, bottom, right, top) in enumerate(islands):
        for j,(l,b,r,t) in enumerate(islands[:i]):
            if left-margin < r+margin and l-margin < right+margin and bottom-margin < t+margin and b-margin < top+margin:
                overlaps.append([j,i])
    return {"overlap_pairs": overlaps, "out_of_bounds": [i for i,(l,b,r,t) in enumerate(islands)
                if min(l,b) < margin or max(r,t) > size-margin or l>=r or b>=t]}
