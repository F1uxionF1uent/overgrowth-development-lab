"""Run a deterministic cross-module prototype independent from the Phoenix runtime."""
import json
from pathlib import Path

from labs.ai import astar, vision
from labs.combat import frames, resources
from labs.engine import drill
from labs.project import mission
from labs.tactics import formation, orders

ROOT = Path(__file__).resolve().parents[1]

def load(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))

def run():
    record = load("design/levels/first-mission.json")
    moves = load("design/mechanics/moves.json")["moves"]
    first = moves[0]
    trial = drill([[True,False,False,False,False],[True,False,True,False,False],
                   [True,False,False,True,False]])
    story = {}
    for choice, rejected in (("deliver","reroute"),("reroute","deliver")):
        events = ["scan","brief","scan","recover",choice,choice,rejected]
        result = mission([record["events"][key] for key in events])
        story[choice] = result
    sight = vision([0,0],[1,0],[2,0],90,8,[[[1,-1],[1.4,1]]])
    route = astar([5,3],[0,1],[4,1],[[2,1]])
    order = orders([], [["approach",True],["hold",True],["follow-route",False]])
    return {
        "mode": "offline_reference",
        "drill": trial,
        "mission": story,
        "sight": sight,
        "route": route,
        "formation": formation([4,1],90,[[-1,0],[0,0],[1,0]]),
        "queue": order,
        "contact": frames(first["startup"],first["active"],first["recovery"],5,
                         [(3,"dummy"),(4,"dummy"),(5,"dummy"),(6,"second")]),
        "stamina": resources(6,8,[-first["cost"],-moves[1]["cost"],2,-moves[1]["cost"]]),
    }

if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
