"""Offline controller and camera contracts. +Y up and -Z view depth."""
from math import exp, radians, tan
from labs.mathematics import rounded
from labs.mathematics import vectors as v
from labs.physics import sweep
from labs.registry import lab

@lab("move-basis")
def move_basis(forward, axes, speed, last_forward=(0, 0, -1)):
    x, _, z = forward
    if x*x + z*z < 1e-12:
        x, _, z = last_forward
    flat = v.unit((x, 0, z))
    right = v.cross(flat, (0, 1, 0))
    raw = v.add(v.scale(right, axes[0]), v.scale(flat, axes[1]))
    return {"velocity": rounded(v.scale(raw, speed/max(1.0,v.length(raw))))}

@lab("camera-lens")
def camera_lens(point, fov_y, aspect, ortho_height=None):
    x, y, z = point
    if aspect <= 0:
        raise ValueError("positive aspect ratio required")
    if ortho_height is not None:
        if ortho_height <= 0:
            raise ValueError("positive orthographic height required")
        half_height = ortho_height / 2
    else:
        if z >= 0:
            return {"xy": None, "visible": False}
        if not 0 < fov_y < 180:
            raise ValueError("FOV must be between 0 and 180 degrees")
        half_height = tan(radians(fov_y)/2) * -z
    nx, ny = x / (half_height*aspect), y / half_height
    return {"xy": rounded((nx,ny)), "visible": -1 <= nx <= 1 and -1 <= ny <= 1 and z < 0}

@lab("camera-boom")
def camera_boom(anchor, desired, obstacle_min, obstacle_max, clearance):
    delta = v.sub(desired, anchor)
    distance = v.length(delta)
    hit = sweep(anchor, delta, obstacle_min, obstacle_max)
    limit = 1.0 if not hit["hit"] else max(0.0, hit["t"] - clearance/max(1e-9, distance))
    return {"camera": rounded(v.add(anchor, v.scale(delta, limit))), "blocked": hit["hit"]}

@lab("camera-switch")
def camera_switch(x, target, rate, frame_seconds):
    if rate < 0 or any(seconds < 0 for seconds in frame_seconds):
        raise ValueError("use nonnegative damping and times")
    positions = []
    for dt in frame_seconds:
        x += (target-x) * (1-exp(-rate*dt))
        positions.append(round(x, 6))
    return {"samples": positions, "total_seconds": round(sum(frame_seconds), 6)}

@lab("commands")
def commands(events, deadzone):
    if not 0 <= deadzone < 1:
        raise ValueError("deadzone must be in [0,1)")
    pressed = set()
    mode = "walk"
    log = []
    for frame, key, value in events:
        if key == "mode" and value != mode:
            pressed.clear()
            mode = value
            log.append([frame, f"mode:{mode}"])
        elif key == "move" and abs(value) > deadzone:
            log.append([frame, f"{mode}:move"])
        elif key not in ("mode", "move"):
            if value and key not in pressed:
                log.append([frame, f"{mode}:{key}"])
                pressed.add(key)
            if not value:
                pressed.discard(key)
    return {"commands": log}
