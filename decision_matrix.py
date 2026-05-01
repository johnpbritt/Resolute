from __future__ import annotations
from typing import Dict

def ensure_decision_state(world_state: Dict) -> Dict:
    world_state.setdefault("decision_matrix", {})
    world_state.setdefault("decision_history", [])
    world_state.setdefault("decision_flags", {})
    return world_state

def _has_active_decision(world_state: Dict) -> bool:
    return bool(world_state.get("decision_matrix", {}).get("active"))

def _current_mission_key(world_state: Dict) -> str:
    intel = world_state.get("active_mission_intel", {}) or {}
    return intel.get("mission_code") or world_state.get("timeline", {}).get("active_thread", "generic")

def maybe_generate_decision_matrix(world_state: Dict, user_input: str = "") -> Dict:
    ensure_decision_state(world_state)
    if _has_active_decision(world_state):
        return world_state

    intel = world_state.get("active_mission_intel", {}) or {}
    combat = world_state.get("combat_state", {}) or {}
    thread = world_state.get("timeline", {}).get("active_thread", "")
    mission_key = _current_mission_key(world_state)
    flags = world_state["decision_flags"].setdefault(mission_key, {})

    discoveries = intel.get("discoveries", [])
    threads = intel.get("threads", [])
    objectives = intel.get("objectives", [])
    pending = world_state.get("pending_tasks", [])

    if combat.get("active") and not flags.get("combat_assessment"):
        flags["combat_assessment"] = True
        world_state["decision_matrix"] = {
            "active": True,
            "title": "Command Assessment",
            "dilemma": "The hostile contact is active. Your next move will determine whether you seize tempo, preserve survivability, or widen the battlespace.",
            "options": [
                {"key": "A", "title": "Press the attack", "description": "Close or fire decisively before the enemy stabilizes.", "risk": "Higher immediate damage exposure."},
                {"key": "B", "title": "Control the battlespace", "description": "Jam, decoy, rotate shields, and degrade the target before striking.", "risk": "May surrender initiative."},
                {"key": "C", "title": "Split force and contain", "description": "Balance combat and mission protection at the same time.", "risk": "Reduced concentration of force."},
                {"key": "D", "title": "Do something unexpected", "description": "Use a hybrid or original command plan.", "risk": "Depends on execution."},
            ],
            "recommended_by": {"Captain O'Connell": "A", "Commander T'Vel": "B", "Sol": "B"},
        }
        return world_state

    if len(discoveries) >= 2 and len(threads) >= 1 and not flags.get("analysis_assessment"):
        flags["analysis_assessment"] = True
        world_state["decision_matrix"] = {
            "active": True,
            "title": "Command Assessment",
            "dilemma": "The mission picture has clarified. The next command choice will define what kind of victory remains possible.",
            "options": [
                {"key": "A", "title": "Stabilize the phenomenon first", "description": "Protect the anomaly or containment structure before secondary actors.", "risk": "Opponents may reposition."},
                {"key": "B", "title": "Confront the intelligent actor first", "description": "Deal with the force shaping the situation before technical stabilization.", "risk": "The underlying system may worsen."},
                {"key": "C", "title": "Split the response", "description": "Divide ships or teams across simultaneous priorities.", "risk": "Operational complexity rises."},
                {"key": "D", "title": "Do something unexpected", "description": "Invent a hybrid solution not represented above.", "risk": "Depends on your judgment."},
            ],
            "recommended_by": {"Captain O'Connell": "C", "Commander T'Vel": "A", "Sol": "C"},
        }
        return world_state

    if ("corridor" in thread.lower() or "contain" in thread.lower() or pending) and len(objectives) >= 1 and not flags.get("mission_assessment"):
        flags["mission_assessment"] = True
        world_state["decision_matrix"] = {
            "active": True,
            "title": "Command Assessment",
            "dilemma": "You have reached a genuine mission inflection point. The crew needs a clear command direction.",
            "options": [
                {"key": "A", "title": "Protect the mission objective", "description": "Prioritize the primary strategic objective.", "risk": "Secondary harm may worsen."},
                {"key": "B", "title": "Protect people in the middle", "description": "Prioritize crews, civilians, or vulnerable actors first.", "risk": "Mission failure becomes more possible."},
                {"key": "C", "title": "Seek leverage first", "description": "Delay commitment long enough to gain an edge.", "risk": "The window may narrow."},
                {"key": "D", "title": "Do something unexpected", "description": "Use your own hybrid approach.", "risk": "Depends on execution."},
            ],
            "recommended_by": {"Captain O'Connell": "A", "Commander T'Vel": "C", "Sol": "C"},
        }
    return world_state

def get_active_decision_matrix(world_state: Dict) -> Dict:
    ensure_decision_state(world_state)
    return world_state.get("decision_matrix", {})

def _infer_choice(user_input: str):
    lowered = user_input.lower().strip()
    if lowered in {"a", "option a", "choose a"} or "option a" in lowered or "choice a" in lowered:
        return "A"
    if lowered in {"b", "option b", "choose b"} or "option b" in lowered or "choice b" in lowered:
        return "B"
    if lowered in {"c", "option c", "choose c"} or "option c" in lowered or "choice c" in lowered:
        return "C"
    if lowered in {"d", "option d", "choose d"} or "option d" in lowered or "choice d" in lowered:
        return "D"
    return None

def maybe_resolve_decision_matrix(world_state: Dict, user_input: str) -> Dict:
    ensure_decision_state(world_state)
    matrix = world_state.get("decision_matrix", {})
    if not matrix.get("active"):
        return world_state

    inferred = _infer_choice(user_input)
    lowered = user_input.lower()
    hybrid = any(x in lowered for x in ["hybrid", "combine", "both", "mix", "unexpected", "instead", "my own plan"])
    if not inferred and not hybrid:
        return world_state

    choice = inferred or "D"
    selected = None
    for option in matrix.get("options", []):
        if option.get("key") == choice:
            selected = option
            break

    world_state.setdefault("decision_history", []).append({
        "title": matrix.get("title", "Command Assessment"),
        "dilemma": matrix.get("dilemma", ""),
        "selected_choice": choice,
        "selected_title": selected.get("title", "Unexpected approach") if selected else "Unexpected approach",
        "player_input": user_input,
    })
    world_state["decision_history"] = world_state["decision_history"][-20:]

    intel = world_state.setdefault("active_mission_intel", {})
    intel.setdefault("completed", [])
    intel.setdefault("scene_beats", [])

    if choice == "A":
        intel["completed"].append("Command selected a direct priority path.")
        intel["scene_beats"].append("The mission has narrowed around a decisive primary objective.")
    elif choice == "B":
        intel["completed"].append("Command selected a protective or restrained path.")
        intel["scene_beats"].append("The mission now prioritizes caution, preservation, or control.")
    elif choice == "C":
        intel["completed"].append("Command selected a divided or leverage-seeking path.")
        intel["scene_beats"].append("The mission has widened into a complex, multi-track response.")
    else:
        intel["completed"].append("Command selected an unexpected hybrid approach.")
        intel["scene_beats"].append("The mission now follows an unconventional command path.")

    world_state["decision_matrix"] = {"active": False}
    return world_state
