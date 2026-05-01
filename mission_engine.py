from __future__ import annotations
from typing import Dict, List, Optional


def get_active_mission(world_state: Dict) -> Optional[Dict]:
    for mission in reversed(world_state.get("missions", [])):
        if mission.get("status") in {"assigned", "active", "paused"}:
            return mission
    return None


def ensure_mission_intel(world_state: Dict) -> Dict:
    mission = get_active_mission(world_state)
    if not mission:
        world_state.pop("active_mission_intel", None)
        return world_state

    mission.setdefault("status", "active")
    mission.setdefault("objectives", [mission.get("orders", "Complete the assigned mission.")])
    mission.setdefault("discoveries", [])
    mission.setdefault("threads", [])
    mission.setdefault("completed", [])
    mission.setdefault("consequences", [])
    mission.setdefault("scene_beats", [])

    if not mission["threads"]:
        premise = mission.get("premise", "Unknown situation.")
        mission["threads"].append(premise)

    world_state["active_mission_intel"] = mission
    return world_state


def _append_unique(items: List[str], value: str) -> None:
    if value and value not in items:
        items.append(value)


def update_mission_intel(world_state: Dict, user_input: str) -> Dict:
    ensure_mission_intel(world_state)
    intel = world_state.get("active_mission_intel")
    if not intel:
        return world_state

    lowered = user_input.lower()

    if any(x in lowered for x in ["scan", "analyze", "analyse", "probe", "sensor", "trace", "locate source"]):
        _append_unique(intel["completed"], "Initial analysis ordered")
        _append_unique(intel["discoveries"], "Signal origin identified")
        _append_unique(intel["threads"], "Why is the signal being generated?")
        _append_unique(intel["scene_beats"], "Scientific investigation deepened.")

    if any(x in lowered for x in ["hail", "open channel", "respond", "negotiate", "mediate", "talk to"]):
        _append_unique(intel["completed"], "Communications established")
        _append_unique(intel["threads"], "Unknown entity communication intent")
        _append_unique(intel["scene_beats"], "Diplomatic angle opened.")

    if any(x in lowered for x in ["deploy", "evacuate", "dispatch", "send team", "away team", "rescue"]):
        _append_unique(intel["completed"], "Operational response launched")
        _append_unique(intel["threads"], "What secondary effects might follow field deployment?")
        _append_unique(intel["scene_beats"], "Field operations now in motion.")

    if any(x in lowered for x in ["attack", "fire", "destroy", "weapons hot", "torpedo", "phasers"]):
        _append_unique(intel["consequences"], "Escalation risk introduced")
        _append_unique(intel["scene_beats"], "Tactical pressure increased.")

    if len(intel["discoveries"]) >= 2:
        intel["objectives"] = ["Resolve anomaly", "Close remaining threads"]

    if len(intel["completed"]) >= 3 and "Stabilize the situation" not in intel["objectives"]:
        intel["objectives"].append("Stabilize the situation")

    intel["discoveries"] = intel["discoveries"][-12:]
    intel["threads"] = intel["threads"][-12:]
    intel["completed"] = intel["completed"][-12:]
    intel["consequences"] = intel["consequences"][-12:]
    intel["scene_beats"] = intel["scene_beats"][-12:]
    return world_state


def get_mission_brief(world_state: Dict) -> Dict:
    ensure_mission_intel(world_state)
    intel = world_state.get("active_mission_intel")
    if not intel:
        return {
            "objectives": [],
            "discoveries": [],
            "threads": [],
            "completed": [],
            "consequences": [],
            "scene_beats": [],
        }

    return {
        "objectives": intel.get("objectives", []),
        "discoveries": intel.get("discoveries", []),
        "threads": intel.get("threads", []),
        "completed": intel.get("completed", []),
        "consequences": intel.get("consequences", []),
        "scene_beats": intel.get("scene_beats", []),
        "mission_code": intel.get("mission_code", "N/A"),
        "title": intel.get("title", "Untitled Mission"),
    }


def format_computer_summary(world_state: Dict) -> str:
    brief = get_mission_brief(world_state)
    if not brief["objectives"] and not brief["threads"]:
        return "No active mission. Current status: between assignments."

    parts = []
    if brief["objectives"]:
        parts.append("Active objectives: " + "; ".join(brief["objectives"]))
    if brief["discoveries"]:
        parts.append("Confirmed discoveries: " + "; ".join(brief["discoveries"]))
    if brief["threads"]:
        parts.append("Unresolved threads: " + "; ".join(brief["threads"]))
    if brief["completed"]:
        parts.append("Completed actions: " + "; ".join(brief["completed"]))
    if brief["consequences"]:
        parts.append("Consequences: " + "; ".join(brief["consequences"]))
    return " ".join(parts)
