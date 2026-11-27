"""Coordinate, curve and rotation experiments."""
from math import acos, cos, isclose, sin, sqrt
from . import vectors
from labs.registry import lab

def rounded(values):
    return [round(value, 6) for value in values]

def unit_q(values):
    return vectors.unit(values)

def lerp(a, b, t):
    return tuple((1 - t) * x + t * y for x, y in zip(a, b, strict=True))

@lab("vector")
def vector(a, b):
    dot = vectors.dot(a, b)
    cross = vectors.cross(a, b)
    la, lb = vectors.length(a), vectors.length(b)
    cosine = None if la * lb == 0 else round(dot / (la * lb), 6)
    return {"dot": dot, "cross": list(cross), "cosine": cosine}

@lab("transform")
def transform(point, scale, radians, offset):
    x, y, z = [p * s for p, s in zip(point, scale, strict=True)]
    c, s = cos(radians), sin(radians)
    return {"point": rounded(vectors.add((c*x + s*z, y, -s*x + c*z), offset))}

@lab("projection")
def projection(point, axis):
    denominator = vectors.dot(axis, axis)
    if not denominator:
        raise ValueError("projection requires a nonzero axis")
    part = vectors.scale(axis, vectors.dot(point, axis) / denominator)
    return {"parallel": rounded(part), "perpendicular": rounded(vectors.sub(point, part))}

@lab("quaternion")
def quaternion(q, r, t, point):
    """Use (x,y,z,w) unit quaternions and shortest-arc Slerp."""
    q, r = unit_q(q), unit_q(r)
    alignment = vectors.dot(q, r)
    if alignment < 0:
        r = vectors.scale(r, -1)
        alignment = -alignment
    if alignment >= 0.9995:
        mixed = unit_q(lerp(q, r, t))
    else:
        theta = acos(max(-1.0, min(alignment, 1.0)))
        mixed = vectors.add(vectors.scale(q, sin((1-t)*theta)/sin(theta)),
                            vectors.scale(r, sin(t*theta)/sin(theta)))
    v, w = mixed[:3], mixed[3]
    twice_cross = vectors.scale(vectors.cross(v, point), 2)
    rotated = vectors.add(vectors.add(point, vectors.scale(twice_cross, w)), vectors.cross(v, twice_cross))
    return {"q": rounded(mixed), "point": rounded(rotated)}

@lab("bezier")
def bezier(points, t):
    if not points or not 0 <= t <= 1:
        raise ValueError("supply at least one point and t in [0,1]")
    row = [tuple(point) for point in points]
    sizes = [len(row)]
    while len(row) > 1:
        row = [lerp(a, b, t) for a, b in zip(row, row[1:])]
        sizes.append(len(row))
    return {"point": rounded(row[0]), "construction_levels": sizes}

@lab("inverse-kinematics")
def inverse_kinematics(upper, lower, target, bend=1):
    x, y = target
    if upper <= 0 or lower <= 0 or bend not in (-1, 1):
        raise ValueError("positive segment lengths and a signed bend are required")
    radius = sqrt(x*x + y*y)
    if isclose(radius, 0.0):
        d = abs(upper-lower)
        unit_x, unit_y = 1, 0
    else:
        d = max(abs(upper-lower), min(radius, upper+lower))
        unit_x, unit_y = x / radius, y / radius
    along = upper if d == 0 else (upper*upper - lower*lower + d*d) / (2*d)
    height = bend * sqrt(max(0, upper*upper - along*along))
    return {"joint": rounded((along*unit_x-height*unit_y, along*unit_y+height*unit_x)),
            "tip": rounded((d*unit_x, d*unit_y)),
            "clamped": not isclose(radius, d)}
