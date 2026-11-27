"""Abstract command, formations and resource simulations."""
from math import cos, radians, sin
from labs.mathematics import rounded
from labs.registry import lab

@lab("selection")
def selection(entities, lower, upper, team):
    return {"selected": sorted(identity for identity,x,y,faction in entities
                               if faction == team and lower[0] <= x <= upper[0]
                               and lower[1] <= y <= upper[1])}

@lab("formation")
def formation(centre, heading, local):
    angle = radians(heading)
    c,s = cos(angle),sin(angle)
    x0,z0 = centre
    return {"slots": [rounded((x0+c*x-s*z, z0+s*x+c*z)) for x,z in local]}

@lab("orders")
def orders(initial, incoming):
    queue = list(initial)
    for order, append in incoming:
        if append:
            queue.append(order)
        else:
            queue = [order]
    return {"queue": queue, "next": queue[0] if queue else None}

@lab("economy")
def economy(resources, turns, cap):
    if not 0 <= resources <= cap:
        raise ValueError("invalid starting resources")
    accepted = []
    trace = [resources]
    for income, upkeep, purchase in turns:
        if min(income, upkeep, purchase) < 0:
            raise ValueError("flows must be nonnegative")
        resources = max(0, min(cap, resources + income - upkeep))
        can_fund = purchase <= resources
        resources -= purchase if can_fund else 0
        accepted.append(can_fund)
        trace.append(resources)
    return {"trace": trace, "purchased": accepted}
