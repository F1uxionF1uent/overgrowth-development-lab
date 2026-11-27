"""Replayable campaign, telemetry and production experiments."""
from collections import deque
from statistics import median
from labs.registry import lab

@lab("story-graph")
def story_graph(start, links, terminals):
    seen = {start}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        for successor in links.get(current, []):
            if successor not in seen:
                seen.add(successor)
                queue.append(successor)
    dead = sorted(node for node in seen if not links.get(node) and node not in terminals)
    return {"reachable": sorted(seen), "unreachable": sorted(set(links) - seen),
            "dead_ends": dead, "endings": sorted(seen & set(terminals))}

@lab("mission")
def mission(events, flags=()):
    state = set(flags)
    checkpoints = []
    consumed = set()
    for identity, required, adds, removes in events:
        if identity not in consumed and set(required) <= state:
            state.difference_update(removes)
            state.update(adds)
            checkpoints.append(identity)
            consumed.add(identity)
    return {"flags": sorted(state), "accepted": checkpoints}

@lab("playtest")
def playtest(sessions):
    if not sessions:
        raise ValueError("requires paired observations")
    completions = sum(bool(done) for _,done,_ in sessions)
    times = [seconds for _,done,seconds in sessions if done]
    return {"n": len(sessions), "completion_rate": round(completions/len(sessions),6),
            "median_seconds": median(times) if times else None}

@lab("acceptance")
def acceptance(checks):
    blockers, failures = [], []
    for requirement,status in checks:
        if status not in ("pass","fail","blocked"):
            raise ValueError("unknown acceptance status")
        if status == "blocked":
            blockers.append(requirement)
        elif status == "fail":
            failures.append(requirement)
    return {"ready": not blockers and not failures, "blocked": blockers, "failures": failures}

@lab("feedback")
def feedback(input_frame, render_frames, audio_frames, budget):
    cue = [frame for frame in render_frames + audio_frames if frame >= input_frame]
    if not cue:
        return {"first_latency": None, "meets_budget": False}
    elapsed = min(cue)-input_frame
    return {"first_latency": elapsed, "meets_budget": elapsed <= budget}

@lab("work-estimate")
def work_estimate(tasks):
    duration = {}
    for name, hours, dependencies in tasks:
        if name in duration or hours < 0:
            raise ValueError("duplicate task or invalid hours")
        if any(dependency not in duration for dependency in dependencies):
            raise ValueError("dependency must precede a task")
        duration[name] = hours + max((duration[key] for key in dependencies), default=0)
    return {"finish_hours": duration, "critical_hours": max(duration.values(), default=0)}
