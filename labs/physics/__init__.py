"""Deterministic integration, swept collision and constraint experiments."""
from math import floor, sqrt
from labs.mathematics import rounded
from labs.mathematics import vectors as v
from labs.registry import lab

@lab("integrate")
def integrate(position, velocity, acceleration, dt, steps):
    if dt <= 0 or steps < 0:
        raise ValueError("dt > 0 and nonnegative step count")
    euler = semi = position
    current = velocity
    for _ in range(steps):
        euler += current * dt
        current += acceleration * dt
        semi += current * dt
    duration = steps * dt
    analytic = position + velocity * duration + acceleration * duration * duration / 2
    return {"explicit": round(euler, 6), "semi_implicit": round(semi, 6),
            "analytic": round(analytic, 6), "end_velocity": round(current, 6)}

@lab("fixed-step")
def fixed_step(frame_ms, step_ms, max_steps):
    if step_ms <= 0 or max_steps <= 0 or any(value < 0 for value in frame_ms):
        raise ValueError("frame and step limits must be valid")
    accumulator = ticks = dropped = 0
    log = []
    for elapsed in frame_ms:
        accumulator += elapsed
        due = floor(accumulator / step_ms)
        run = min(due, max_steps)
        accumulator -= due * step_ms
        ticks += run
        dropped += due - run
        log.append(run)
    return {"ticks": ticks, "remainder_ms": accumulator, "steps_per_frame": log, "dropped_ticks": dropped}

@lab("sweep")
def sweep(start, delta, lower, upper):
    if not (len(start) == len(delta) == len(lower) == len(upper)):
        raise ValueError("dimensions differ")
    near, far = 0.0, 1.0
    for origin, move, lo, hi in zip(start, delta, lower, upper, strict=True):
        if hi < lo:
            raise ValueError("bounds reversed")
        if move == 0:
            if not lo <= origin <= hi:
                return {"hit": False, "t": None}
        else:
            entry, exit_ = sorted(((lo - origin) / move, (hi - origin) / move))
            near = max(near, entry)
            far = min(far, exit_)
            if near > far:
                return {"hit": False, "t": None}
    return {"hit": True, "t": round(near, 6)}

@lab("impulse")
def impulse(u, w, m, n, restitution):
    if m <= 0 or n <= 0 or not 0 <= restitution <= 1:
        raise ValueError("positive masses and restitution in [0,1] are required")
    # 1D bodies are ordered left to right. Positive speed is rightward.
    j = max(0.0, (1 + restitution) * (u - w) / (1/m + 1/n))
    after_a, after_b = u - j/m, w + j/n
    return {"j": round(j, 6), "after": rounded((after_a, after_b)),
            "momentum": round(m*after_a + n*after_b, 6)}

@lab("constraint")
def constraint(a, b, rest, inv_a, inv_b):
    if rest < 0 or inv_a < 0 or inv_b < 0:
        raise ValueError("nonnegative rest distance and inverse masses")
    delta = v.sub(b, a)
    length = v.length(delta)
    if length == 0 or inv_a + inv_b == 0:
        return {"a": a, "b": b, "error": round(length-rest, 6)}
    offset = v.scale(delta, (length-rest)/(length*(inv_a+inv_b)))
    a_new = v.add(a, v.scale(offset, inv_a))
    b_new = v.sub(b, v.scale(offset, inv_b))
    return {"a": rounded(a_new), "b": rounded(b_new), "error": round(v.length(v.sub(a_new, b_new))-rest, 6)}

@lab("ballistic")
def ballistic(origin, speed, gravity, t):
    if t < 0:
        raise ValueError("nonnegative time required")
    a = v.add(origin, v.scale(speed, t))
    return {"point": rounded(v.add(a, v.scale(gravity,t*t/2))),
            "velocity": rounded(v.add(speed,v.scale(gravity,t)))}
