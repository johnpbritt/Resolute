from __future__ import annotations
from typing import Dict, List


def ensure_campaign_structures(world_state: Dict) -> Dict:
    world_state.setdefault("missions", [])
    world_state.setdefault("episodes", [])
    world_state.setdefault("downtime", [])
    world_state.setdefault("persistent_changes", [])
    world_state.setdefault("consequences", [])
    world_state.setdefault("timeline", {})
    world_state["timeline"].setdefault("recent_events", [])
    world_state["timeline"].setdefault("active_thread", "No active thread.")
    world_state["timeline"].setdefault("current_location", "USS Resolute")
    world_state.setdefault("ship", {})
    world_state["ship"].setdefault("improvements", [])
    world_state["ship"].setdefault("status", "Operational")
    world_state.setdefault("command", {})
    world_state["command"].setdefault("direct_superior", "Admiral T'Lan")
    world_state["command"].setdefault("current_orders_source", "Starfleet Command")
    world_state["command"].setdefault("current_orders_text", "")
    return world_state


def get_active_mission(world_state: Dict) -> Dict | None:
    ensure_campaign_structures(world_state)
    for mission in reversed(world_state["missions"]):
        if mission.get("status") in {"assigned", "active", "paused"}:
            return mission
    return None


def start_mission(world_state: Dict, mission: Dict) -> Dict:
    ensure_campaign_structures(world_state)
    mission.setdefault("status", "assigned")
    mission.setdefault("objectives", [mission.get("orders", "Complete the assigned Starfleet mission.")])
    mission.setdefault("developments", [])
    mission.setdefault("consequences", [])
    mission.setdefault("persistent_effects", [])
    mission.setdefault("notes", [])
    mission.setdefault("resolution_summary", "")
    world_state["missions"].append(mission)
    world_state["timeline"]["active_thread"] = mission.get("premise", "A new mission has been assigned.")
    world_state["timeline"]["current_location"] = mission.get("location", world_state["timeline"]["current_location"])
    world_state["timeline"]["recent_events"].append(f"Mission assigned: {mission.get('mission_code', 'N/A')} {mission.get('title', 'Untitled')}")
    world_state["timeline"]["recent_events"] = world_state["timeline"]["recent_events"][-20:]
    world_state["command"]["current_orders_source"] = mission.get("command_source", "Starfleet Command")
    world_state["command"]["current_orders_text"] = mission.get("orders", "")
    return world_state


def add_mission_development(world_state: Dict, note: str) -> Dict:
    mission = get_active_mission(world_state)
    if mission:
        mission.setdefault("developments", []).append(note)
        mission["developments"] = mission["developments"][-20:]
        world_state["timeline"]["recent_events"].append(note)
        world_state["timeline"]["recent_events"] = world_state["timeline"]["recent_events"][-20:]
    return world_state


def resolve_mission(world_state: Dict, outcome: str, summary: str, consequences: List[str] | None = None, persistent_effects: List[str] | None = None) -> Dict:
    ensure_campaign_structures(world_state)
    mission = get_active_mission(world_state)
    if not mission:
        return world_state

    mission["status"] = "resolved"
    mission["outcome"] = outcome
    mission["resolution_summary"] = summary

    if consequences:
        mission.setdefault("consequences", []).extend(consequences)
        world_state["consequences"].extend(consequences)

    if persistent_effects:
        mission.setdefault("persistent_effects", []).extend(persistent_effects)
        world_state["persistent_changes"].extend(persistent_effects)

    world_state["timeline"]["recent_events"].append(f"Mission resolved: {mission.get('mission_code', 'N/A')} — {outcome}")
    if summary:
        world_state["timeline"]["recent_events"].append(f"Resolution summary: {summary}")
    world_state["timeline"]["recent_events"] = world_state["timeline"]["recent_events"][-20:]
    world_state["timeline"]["active_thread"] = "Mission complete. The crew has entered an open period between assignments."
    world_state["command"]["current_orders_text"] = ""
    return world_state


def enter_downtime(world_state: Dict, title: str, description: str, ship_changes: List[str] | None = None) -> Dict:
    ensure_campaign_structures(world_state)
    entry = {
        "title": title,
        "description": description,
        "ship_changes": ship_changes or [],
    }
    world_state["downtime"].append(entry)
    world_state["downtime"] = world_state["downtime"][-20:]
    for change in entry["ship_changes"]:
        if change not in world_state["ship"]["improvements"]:
            world_state["ship"]["improvements"].append(change)
        if change not in world_state["persistent_changes"]:
            world_state["persistent_changes"].append(change)
    world_state["timeline"]["recent_events"].append(f"Downtime event: {title}")
    world_state["timeline"]["active_thread"] = description
    world_state["timeline"]["recent_events"] = world_state["timeline"]["recent_events"][-20:]
    return world_state
