from __future__ import annotations
from typing import Dict, List
import random

MISSION_SEEDS = [
    {
        "title": "Recall Corridor",
        "premise": "A detached asset has stopped responding after a routine patrol report ended mid-transmission.",
        "orders": "Locate the asset, determine the cause, and secure the corridor.",
        "category": "Reconnaissance",
        "location": "Outer patrol corridor",
    },
    {
        "title": "Pressure from Above",
        "premise": "Political pressure is building around a volatile border situation that now requires direct oversight.",
        "orders": "Stabilize the situation before command loses room to maneuver.",
        "category": "Diplomatic",
        "location": "Federation border zone",
    },
    {
        "title": "Pattern Integrity Failure",
        "premise": "Science Directorate has flagged a recurring anomaly pattern connected to recent mission data.",
        "orders": "Investigate the anomaly and prevent secondary failures.",
        "category": "Scientific",
        "location": "Anomaly corridor",
    },
]

def maybe_spawn_dynamic_mission(world_state: Dict) -> Dict | None:
    if any(m.get("status") in {"assigned", "active", "paused"} for m in world_state.get("missions", [])):
        return None

    if not world_state.get("consequences") and not world_state.get("threat_contacts"):
        return None

    seed = random.choice(MISSION_SEEDS)
    episode_number = len(world_state.get("episodes", [])) + 1
    return {
        "mission_code": f"TFR-DYN-{episode_number:03d}",
        "title": seed["title"],
        "premise": seed["premise"],
        "orders": seed["orders"],
        "category": seed["category"],
        "location": seed["location"],
        "status": "assigned",
        "command_source": "Admiral T'Lan via Starfleet Command",
    }
