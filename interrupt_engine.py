from __future__ import annotations
from typing import Dict, List


def ensure_interrupt_state(world_state: Dict) -> Dict:
    world_state.setdefault("interrupt_queue", [])
    world_state.setdefault("interrupt_history", [])
    world_state.setdefault("scene_clock", 0)
    world_state.setdefault("interrupt_flags", {})
    return world_state


def advance_scene_clock(world_state: Dict) -> Dict:
    ensure_interrupt_state(world_state)
    world_state["scene_clock"] = int(world_state.get("scene_clock", 0)) + 1
    return world_state


def _recent_interrupt_exists(world_state: Dict, text: str) -> bool:
    history = world_state.get("interrupt_history", [])
    lowered = text.strip().lower()
    for item in history[-8:]:
        if str(item.get("line", "")).strip().lower() == lowered:
            return True
    return False


def _queue_interrupt(world_state: Dict, speaker: str, line: str, category: str, source: str = "") -> None:
    ensure_interrupt_state(world_state)
    if not line or _recent_interrupt_exists(world_state, line):
        return
    world_state["interrupt_queue"].append({
        "speaker": speaker,
        "line": line,
        "category": category,
        "source": source,
        "clock": int(world_state.get("scene_clock", 0)),
    })
    world_state["interrupt_queue"] = world_state["interrupt_queue"][-12:]


def _mission_relevant_interrupts(world_state: Dict) -> List[Dict]:
    intel = world_state.get("active_mission_intel", {}) or {}
    contacts = world_state.get("sensor_contacts", []) or []
    threats = world_state.get("threat_contacts", []) or []
    pending = world_state.get("pending_tasks", []) or []
    thread = world_state.get("timeline", {}).get("active_thread", "")

    generated: List[Dict] = []
    flags = world_state.setdefault("interrupt_flags", {})
    mission_key = intel.get("mission_code") or thread or "generic"
    mission_flags = flags.setdefault(mission_key, {})

    if threats and not mission_flags.get("threat_posture_interrupt"):
        threat = threats[-1].get("name", "hostile contact")
        generated.append({
            "speaker": "Sol",
            "line": f"The tactical picture just changed. {threat} has altered posture and is no longer holding steady.",
            "category": "threat_shift",
            "source": threat,
        })
        mission_flags["threat_posture_interrupt"] = True

    if pending:
        for task in pending:
            desc = task.get("description", "").lower()
            assigned = task.get("assigned_to", "")
            result_type = task.get("result_type", "")
            flag_key = f"pending::{assigned}::{result_type}"
            if mission_flags.get(flag_key):
                continue

            if result_type == "detached_ship_report":
                generated.append({
                    "speaker": "Sol",
                    "line": "A detached unit is nearing a report threshold. We should expect a field update shortly.",
                    "category": "task_progress",
                    "source": assigned,
                })
                mission_flags[flag_key] = True
                break

            if result_type == "away_team_report":
                generated.append({
                    "speaker": "Captain O'Connell",
                    "line": "The away team is approaching a real answer, Admiral. We should have something useful momentarily.",
                    "category": "task_progress",
                    "source": assigned,
                })
                mission_flags[flag_key] = True
                break

            if result_type == "analysis_report":
                generated.append({
                    "speaker": "Commander T'Vel",
                    "line": "My analysis is converging. The next refinement should be operationally significant.",
                    "category": "task_progress",
                    "source": assigned,
                })
                mission_flags[flag_key] = True
                break

    if intel.get("threads") and not mission_flags.get("thread_pressure_interrupt"):
        unresolved = intel["threads"][0]
        generated.append({
            "speaker": "Sol",
            "line": f"The unresolved thread is tightening around one point: {unresolved}.",
            "category": "thread_pressure",
            "source": unresolved,
        })
        mission_flags["thread_pressure_interrupt"] = True

    if contacts and not mission_flags.get("contact_relevance_interrupt"):
        contact = contacts[-1]
        c_name = contact.get("name", "contact")
        c_type = contact.get("type", "contact")
        if c_type in {"threat", "hail", "contact", "sector"}:
            generated.append({
                "speaker": "Commander T'Vel",
                "line": f"The latest sensor contact is not background noise. {c_name} is now materially relevant to the mission picture.",
                "category": "contact_relevance",
                "source": c_name,
            })
            mission_flags["contact_relevance_interrupt"] = True

    return generated


def generate_interrupts_v2(world_state: Dict) -> List[Dict]:
    ensure_interrupt_state(world_state)
    generated = _mission_relevant_interrupts(world_state)
    for item in generated:
        _queue_interrupt(
            world_state,
            item.get("speaker", "Computer"),
            item.get("line", ""),
            item.get("category", "mission"),
            item.get("source", ""),
        )
    return generated


def resolve_interrupts(world_state: Dict) -> List[Dict]:
    ensure_interrupt_state(world_state)
    if not world_state["interrupt_queue"]:
        return []

    interrupt = world_state["interrupt_queue"].pop(0)
    world_state["interrupt_history"].append(interrupt)
    world_state["interrupt_history"] = world_state["interrupt_history"][-30:]

    intel = world_state.setdefault("active_mission_intel", {})
    intel.setdefault("scene_beats", [])
    line = interrupt.get("line", "")
    if line and line not in intel["scene_beats"]:
        intel["scene_beats"].append(line)
        intel["scene_beats"] = intel["scene_beats"][-20:]

    return [{"speaker": interrupt.get("speaker", "Computer"), "line": line}]
