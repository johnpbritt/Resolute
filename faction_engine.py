from __future__ import annotations
from typing import Dict, List
import random

DEFAULT_FACTIONS = {
    "Starfleet Command": {"alignment": 80, "pressure": 35, "favor": 0},
    "Federation Council": {"alignment": 70, "pressure": 25, "favor": 0},
    "Border Colonies": {"alignment": 60, "pressure": 15, "favor": 0},
    "Science Directorate": {"alignment": 72, "pressure": 20, "favor": 0},
    "Outside Powers": {"alignment": 50, "pressure": 20, "favor": 0},
}
DEFAULT_REPUTATION = {
    "Starfleet": 80,
    "Colonies": 60,
    "Science Circles": 65,
    "Outside Powers": 50,
    "Command Autonomy": 70,
}

def ensure_faction_state(world_state: Dict) -> Dict:
    factions = world_state.setdefault("factions", {})
    for name, values in DEFAULT_FACTIONS.items():
        factions.setdefault(name, values.copy())
    rep = world_state.setdefault("reputation", {})
    for name, value in DEFAULT_REPUTATION.items():
        rep.setdefault(name, value)
    world_state.setdefault("political_threads", [])
    return world_state

def _bump(d: Dict, key: str, delta: int, low: int = 0, high: int = 100) -> None:
    d[key] = max(low, min(high, int(d.get(key, 0)) + delta))

def update_faction_pressure(world_state: Dict, mission_outcome: str | None = None, user_input: str = "") -> Dict:
    ensure_faction_state(world_state)
    lowered = user_input.lower()
    factions = world_state["factions"]
    rep = world_state["reputation"]

    if mission_outcome == "Success":
        _bump(factions["Starfleet Command"], "alignment", 2)
        _bump(factions["Border Colonies"], "alignment", 1)
        _bump(rep, "Starfleet", 2)
        _bump(rep, "Colonies", 1)
        _bump(rep, "Command Autonomy", 1)
    elif mission_outcome == "Failure":
        _bump(factions["Starfleet Command"], "pressure", 5)
        _bump(factions["Federation Council"], "pressure", 3)
        _bump(rep, "Starfleet", -3)
        _bump(rep, "Command Autonomy", -4)
    elif mission_outcome == "Partial Success":
        _bump(factions["Science Directorate"], "alignment", 1)
        _bump(factions["Starfleet Command"], "pressure", 2)
        _bump(rep, "Science Circles", 1)

    if any(x in lowered for x in ["report", "inform starfleet", "brief command"]):
        _bump(factions["Starfleet Command"], "alignment", 1)
        _bump(rep, "Starfleet", 1)

    if any(x in lowered for x in ["ignore orders", "delay report", "withhold"]):
        _bump(factions["Starfleet Command"], "pressure", 4)
        _bump(rep, "Command Autonomy", -3)
        _bump(rep, "Starfleet", -2)

    if any(x in lowered for x in ["rescue", "evacuate", "relief", "protect civilians"]):
        _bump(rep, "Colonies", 2)

    if any(x in lowered for x in ["science", "analyze", "analyse", "research"]):
        _bump(rep, "Science Circles", 1)

    if any(x in lowered for x in ["attack", "destroy", "fire", "torpedo"]):
        _bump(rep, "Outside Powers", -2)
        _bump(factions["Outside Powers"], "pressure", 3)

    return world_state

def maybe_generate_political_event(world_state: Dict) -> List[Dict]:
    ensure_faction_state(world_state)
    factions = world_state["factions"]
    rep = world_state["reputation"]
    mission_active = any(
        m.get("status") in {"assigned", "active", "paused"}
        for m in world_state.get("missions", [])
    )
    events: List[Dict] = []

    if not mission_active and factions["Starfleet Command"]["pressure"] >= 45 and random.random() < 0.25:
        events.append({
            "speaker": "Admiral T'Lan",
            "line": "Command pressure is rising. Use this interval to sharpen the picture before the next operation narrows your choices.",
            "type": "political_pressure",
        })

    if rep["Colonies"] >= 70 and random.random() < 0.18:
        events.append({
            "speaker": "Captain O'Connell",
            "line": "We've received a favorable note from the border colonies. Word of our last intervention is traveling.",
            "type": "favor_call",
        })

    if rep["Science Circles"] >= 72 and random.random() < 0.16:
        events.append({
            "speaker": "Commander T'Vel",
            "line": "The Science Directorate has requested priority access to our anomaly findings. They regard this mission as strategically significant.",
            "type": "science_interest",
        })

    if rep["Command Autonomy"] <= 55 and not mission_active and random.random() < 0.16:
        events.append({
            "speaker": "Admiral T'Lan",
            "line": "Your freedom of action is being discussed above our level. Future latitude will depend on how cleanly the next operation concludes.",
            "type": "autonomy_warning",
        })

    return events
