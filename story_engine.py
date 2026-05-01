from __future__ import annotations
from datetime import datetime
from typing import Tuple, List, Dict, Any
import re

from ai_layer import generate_episode_response
from import_tool import parse_notes_to_entries
from campaign_state import ensure_campaign_structures, get_active_mission, add_mission_development, resolve_mission, enter_downtime, start_mission
from conversation_engine import choose_expected_speakers, sanitize_dialogue
from passive_events import ensure_passive_event_state, queue_passive_event, increment_turn_counter, process_passive_events, passive_event_to_dialogue
from interrupt_engine import ensure_interrupt_state, advance_scene_clock, generate_interrupts_v2, resolve_interrupts
from character_evolution import ensure_character_arc_state, update_character_arcs, build_recommendation_matrix
from faction_engine import ensure_faction_state, update_faction_pressure, maybe_generate_political_event
from combat_engine import ensure_combat_state, maybe_enter_combat, process_combat_orders
from dynamic_mission_generator import maybe_spawn_dynamic_mission
from mission_engine import ensure_mission_intel, update_mission_intel, format_computer_summary
from episode_structure import ensure_episode_structure, update_episode_structure
from snapshot_engine import ensure_snapshot_state, create_command_snapshot, list_command_snapshots, restore_previous_snapshot, restore_named_snapshot
from pending_task_engine import ensure_pending_task_state, maybe_create_task_from_input, resolve_due_tasks, advance_world_without_player_push
from decision_matrix import ensure_decision_state, maybe_generate_decision_matrix, get_active_decision_matrix, maybe_resolve_decision_matrix

def _advance_stardate(stardate: str) -> str:
    try:
        return f"{float(stardate)+0.017:.3f}"
    except Exception:
        return stardate

def _dedupe_dialogue(dialogue: List[Dict[str, str]]) -> List[Dict[str, str]]:
    seen = set()
    filtered = []
    for item in dialogue:
        if not isinstance(item, dict):
            continue
        speaker = str(item.get("speaker", "")).strip()
        line = str(item.get("line", "")).strip()
        if not speaker or not line:
            continue
        key = (speaker, line)
        if key in seen:
            continue
        seen.add(key)
        filtered.append({"speaker": speaker, "line": line})
    return filtered

def _dialogue_adds_new_information(world_state: dict, item: Dict[str, str]) -> bool:
    speaker = str(item.get("speaker", "")).strip()
    line = str(item.get("line", "")).strip().lower()
    if not speaker or not line:
        return False
    if speaker.lower() == "computer":
        return True
    recent = world_state.setdefault("dialogue_memory", {}).setdefault(speaker, [])
    return line not in recent

def _filter_new_information_dialogue(world_state: dict, dialogue: List[Dict[str, str]]) -> List[Dict[str, str]]:
    filtered = []
    history = world_state.setdefault("dialogue_memory", {})
    for item in dialogue:
        if _dialogue_adds_new_information(world_state, item):
            filtered.append(item)
            speaker = str(item["speaker"]).strip()
            line = str(item["line"]).strip().lower()
            if speaker.lower() != "computer":
                history.setdefault(speaker, []).append(line)
                history[speaker] = history[speaker][-8:]
    return filtered

def _normalize_command(text: str) -> str:
    cleaned = text.strip().lower()
    cleaned = re.sub(r"[,:;.!?]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned

def _clean_scene_text(text: str) -> str:
    if not text:
        return ""
    return re.sub(r"\n{3,}", "\n\n", text.replace("\\n", "\n")).strip()

def _update_alert_state(world_state: dict, user_input: str) -> None:
    lowered = user_input.lower()
    command = world_state.setdefault("command", {})
    timeline = world_state.setdefault("timeline", {})
    timeline.setdefault("recent_events", [])
    if "red alert" in lowered:
        command["alert_status"] = "red"; timeline["recent_events"].append("Alert status changed to Red Alert.")
    elif "yellow alert" in lowered:
        command["alert_status"] = "yellow"; timeline["recent_events"].append("Alert status changed to Yellow Alert.")
    elif "blue alert" in lowered:
        command["alert_status"] = "blue"; timeline["recent_events"].append("Alert status changed to Blue Alert.")
    elif "green alert" in lowered or "stand down" in lowered:
        command["alert_status"] = "green"; timeline["recent_events"].append("Alert status changed to Green Alert.")
    timeline["recent_events"] = timeline["recent_events"][-30:]

def _apply_state_updates(world_state: dict, updates: Dict[str, Any]) -> None:
    if not isinstance(updates, dict):
        return
    timeline_updates = updates.get("timeline")
    if isinstance(timeline_updates, dict):
        timeline = world_state.setdefault("timeline", {})
        for key, value in timeline_updates.items():
            if key == "recent_events_append" and isinstance(value, list):
                timeline.setdefault("recent_events", []); timeline["recent_events"].extend(value)
            elif key in {"current_location", "active_thread", "current_stardate"} and isinstance(value, str):
                timeline[key] = value
    command_updates = updates.get("command_updates")
    if isinstance(command_updates, dict):
        command = world_state.setdefault("command", {})
        for key, value in command_updates.items():
            if isinstance(value, str):
                command[key] = value
    contacts_append = updates.get("sensor_contacts_append")
    if isinstance(contacts_append, list):
        world_state.setdefault("sensor_contacts", []); world_state["sensor_contacts"].extend([c for c in contacts_append if isinstance(c, dict)])
    threat_append = updates.get("threat_contacts_append")
    if isinstance(threat_append, list):
        world_state.setdefault("threat_contacts", []); world_state["threat_contacts"].extend([c for c in threat_append if isinstance(c, dict)])
    world_state.setdefault("timeline", {}).setdefault("recent_events", [])
    world_state["timeline"]["recent_events"] = world_state["timeline"]["recent_events"][-30:]
    world_state["sensor_contacts"] = world_state.get("sensor_contacts", [])[-20:]
    world_state["threat_contacts"] = world_state.get("threat_contacts", [])[-20:]

def _update_memory_from_dialogue(world_state: dict, dialogue: List[Dict[str, str]], user_input: str) -> None:
    world_state.setdefault("crew_memory", {})
    lowered = user_input.lower()
    for item in dialogue:
        speaker = item.get("speaker")
        if not speaker:
            continue
        world_state["crew_memory"].setdefault(speaker, [])
        memory = None
        if speaker == "Captain O'Connell" and any(x in lowered for x in ["course", "take us in", "status", "fleet", "suggest", "attack", "close range"]):
            memory = "Handled a live bridge exchange with confidence and pressure toward initiative."
        elif speaker == "Commander T'Vel" and any(x in lowered for x in ["scan", "analyze", "analyse", "probability", "status", "precision"]):
            memory = "Refined command analysis during a live bridge exchange."
        elif speaker == "Sol":
            memory = "Supported bridge operations as both advisor and integrated intelligence."
        elif speaker == "Admiral T'Lan":
            memory = "Delivered strategic direction through the chain of command."
        if memory and memory not in world_state["crew_memory"][speaker]:
            world_state["crew_memory"][speaker].append(memory)

def _handle_reports_and_passive_events(world_state: dict, user_input: str) -> None:
    lowered = user_input.lower()
    mission = get_active_mission(world_state)
    mission_code = mission.get("mission_code", "GENERIC") if mission else "GENERIC"
    mission_flags = world_state.setdefault("mission_flags", {})
    mission_flags.setdefault(mission_code, {})
    if any(x in lowered for x in ["analyze", "analyse", "scan", "trace", "determine origin", "where it originated", "locate source"]):
        if not mission_flags[mission_code].get("signal_origin_reported", False):
            queue_passive_event(world_state, {"speaker": "Commander T'Vel", "line": "I have the result. The signal originated deeper along the corridor than initial telemetry suggested. Its carrier profile appears deliberate rather than naturally emergent.", "delay_turns": 1})
            world_state.setdefault("sensor_contacts", []).append({"name": "Probable Signal Origin", "type": "contact", "x": 700, "y": 130})
            mission_flags[mission_code]["signal_origin_reported"] = True

def _update_fluid_campaign_state(world_state: dict, user_input: str) -> None:
    ensure_campaign_structures(world_state)
    lowered = user_input.lower()
    mission = get_active_mission(world_state)
    if mission:
        if mission.get("status") == "assigned":
            mission["status"] = "active"
        if any(x in lowered for x in ["scan", "analyze", "analyse", "interview", "question", "probe", "inspect", "recon"]):
            add_mission_development(world_state, f"Mission development: investigative action taken — {user_input}")
        if any(x in lowered for x in ["negotiate", "hail", "meet with", "mediate", "talk to"]):
            add_mission_development(world_state, f"Mission development: diplomatic engagement initiated — {user_input}")
        if any(x in lowered for x in ["deploy", "evacuate", "stabilize", "coordinate relief", "send", "dispatch", "away team"]):
            add_mission_development(world_state, f"Mission development: operational response initiated — {user_input}")
        if any(x in lowered for x in ["mission accomplished", "situation resolved", "we're done here", "stand down"]):
            resolve_mission(world_state, outcome="Success", summary="The mission concluded successfully through command action.", consequences=["Starfleet confidence in Task Force Resolute increased."], persistent_effects=[])
            update_faction_pressure(world_state, mission_outcome="Success", user_input=user_input)
        else:
            update_faction_pressure(world_state, mission_outcome=None, user_input=user_input)
    else:
        if "dry dock" in lowered:
            enter_downtime(world_state, title="Dry Dock Refit", description="The Resolute enters dry dock for inspection, improvement, and quiet reflection between missions.", ship_changes=["Dry dock refit completed and reflected in ship systems history."])

def _maybe_spawn_dynamic_mission(world_state: dict) -> None:
    mission = maybe_spawn_dynamic_mission(world_state)
    if mission:
        start_mission(world_state, mission)
        world_state.setdefault("episodes", []).append({"episode_number": len(world_state.get("episodes", [])) + 1, "title": mission["title"], "premise": mission["premise"], "status": "active", "category": mission.get("category", "Unknown"), "mission_code": mission.get("mission_code", "N/A")})
        world_state.setdefault("timeline", {}).setdefault("recent_events", []).append(f"Dynamic mission assigned: {mission['mission_code']} {mission['title']}")

def maybe_add_recommendation_dialogue(world_state: dict, user_input: str, payload: Dict[str, Any]) -> None:
    if not any(t in user_input.lower() for t in ["what do you recommend", "recommendation", "options", "best course", "advice", "thoughts"]):
        return
    matrix = build_recommendation_matrix(world_state, user_input)
    existing = [d.get("speaker") for d in payload.get("dialogue", []) if isinstance(d, dict)]
    for speaker in ["Captain O'Connell", "Commander T'Vel", "Sol"]:
        if speaker not in existing and speaker in matrix:
            payload.setdefault("dialogue", []).append({"speaker": speaker, "line": matrix[speaker]})

def handle_computer_query(world_state: dict, user_input: str):
    command = _normalize_command(user_input)
    if not command.startswith("computer"):
        return None
    ensure_snapshot_state(world_state)
    if "create command snapshot" in command:
        name = create_command_snapshot(world_state)
        return {"scene_text": "Computer interface active.", "dialogue": [{"speaker": "Computer", "line": f"Command snapshot created: {name}"}], "state_updates": {}, "log_summary": f"Snapshot created: {name}"}
    if "list command snapshots" in command or "list snapshots" in command:
        names = list_command_snapshots(world_state)
        line = "No command snapshots currently stored." if not names else "Available command snapshots: " + "; ".join(names)
        return {"scene_text": "Computer interface active.", "dialogue": [{"speaker": "Computer", "line": line}], "state_updates": {}, "log_summary": "Snapshot list requested."}
    if "restore previous snapshot" in command:
        restored = restore_previous_snapshot(world_state)
        if restored is None:
            restored = world_state; line = "No previous command snapshot is available."
        else:
            line = "Previous command snapshot restored."
        return {"scene_text": "Computer interface active.", "dialogue": [{"speaker": "Computer", "line": line}], "state_updates": {}, "log_summary": line, "restored_world_state": restored}
    if "restore snapshot" in command:
        snapshot_name = command.split("restore snapshot", 1)[1].strip()
        restored = restore_named_snapshot(world_state, snapshot_name)
        if restored is None:
            restored = world_state; line = f"Unable to locate command snapshot {snapshot_name}."
        else:
            line = f"Command snapshot restored: {snapshot_name}"
        return {"scene_text": "Computer interface active.", "dialogue": [{"speaker": "Computer", "line": line}], "state_updates": {}, "log_summary": line, "restored_world_state": restored}
    if "episode phase" in command:
        episode = world_state.get("episode_structure", {})
        return {"scene_text": "Computer interface active.", "dialogue": [{"speaker": "Computer", "line": f"Current episode phase: {episode.get('phase', 'unknown')}. Current dramatic beat: {episode.get('beat', 'No beat recorded.')}"}], "state_updates": {}, "log_summary": "Episode phase requested."}
    return {"scene_text": "Computer interface active.", "dialogue": [{"speaker": "Computer", "line": format_computer_summary(world_state)}], "state_updates": {}, "log_summary": "Computer query executed."}

def _format_decision_matrix_block(matrix: Dict) -> List[str]:
    lines = []
    if not matrix.get("active"):
        return lines
    lines.append("**Command Assessment**")
    lines.append(matrix.get("dilemma", "A decision point has emerged."))
    lines.append("")
    for option in matrix.get("options", []):
        lines.append(f"- **{option.get('key')}. {option.get('title')}** — {option.get('description')}")
        lines.append(f"  Risk: {option.get('risk')}")
    lines.append("")
    recs = matrix.get("recommended_by", {})
    if recs:
        lines.append("Recommended lean: " + "; ".join([f"{k}: {v}" for k, v in recs.items()]))
    lines.append("Respond with A, B, C, or D — or give a hybrid / unexpected plan in your own words.")
    return lines

def get_current_briefing(world_state: dict) -> str:
    ensure_campaign_structures(world_state); ensure_passive_event_state(world_state); ensure_interrupt_state(world_state); ensure_character_arc_state(world_state); ensure_faction_state(world_state); ensure_combat_state(world_state); ensure_mission_intel(world_state); ensure_episode_structure(world_state); ensure_snapshot_state(world_state); ensure_pending_task_state(world_state); ensure_decision_state(world_state)
    player = world_state["player"]; ship = world_state["ship"]; timeline = world_state["timeline"]; current_mission = get_active_mission(world_state)
    briefing = f"### Scene\n\nThe year is **{timeline['calendar_year']}**. Stardate **{timeline['current_stardate']}**.\nYou are **{player['rank']} {player['name']}**, {player['title']}, aboard the **{ship['name']}** under **{ship['commanding_officer']}**.\n"
    if current_mission:
        briefing += f"\nThe current mission remains active under code **{current_mission.get('mission_code', 'N/A')}**.\n"
    briefing += f"\n**Status Update**\n- Location: {timeline.get('current_location', 'Unknown location')}\n- Active thread: {timeline.get('active_thread', 'Awaiting developments.')}\n- Alert: {world_state.get('command', {}).get('alert_status', 'green').title()} Alert\n"
    matrix = get_active_decision_matrix(world_state)
    if matrix.get("active"):
        briefing += "\n" + "\n".join(_format_decision_matrix_block(matrix)) + "\n"
    return briefing

def process_player_input(world_state: dict, user_input: str) -> Tuple[str, dict, str]:
    ensure_campaign_structures(world_state); ensure_passive_event_state(world_state); ensure_interrupt_state(world_state); ensure_character_arc_state(world_state); ensure_faction_state(world_state); ensure_combat_state(world_state); ensure_mission_intel(world_state); ensure_episode_structure(world_state); ensure_snapshot_state(world_state); ensure_pending_task_state(world_state); ensure_decision_state(world_state)

    computer_payload = handle_computer_query(world_state, user_input)
    if computer_payload is not None:
        restored_world_state = computer_payload.pop("restored_world_state", world_state)
        output = computer_payload.get("scene_text", "")
        dialogue = _dedupe_dialogue(computer_payload.get("dialogue", []))
        lines = ["### Scene", "", output, ""]
        for item in dialogue:
            lines.append(f"**{item.get('speaker', 'Computer')}:** {item.get('line', '')}")
            lines.append("")
        lines.append("**Status Update**")
        lines.append(f"- Location: {restored_world_state.get('timeline', {}).get('current_location', 'Unknown location')}")
        lines.append(f"- Alert: {restored_world_state.get('command', {}).get('alert_status', 'green').title()} Alert")
        output_text = "\n".join(lines)
        restored_world_state.setdefault("ui_state", {})["last_scene_output"] = output_text
        restored_world_state["ui_state"]["last_processed_input"] = user_input
        restored_world_state["ui_state"]["last_error"] = ""
        return output_text, restored_world_state, computer_payload.get("log_summary", "Computer query executed.")

    maybe_resolve_decision_matrix(world_state, user_input)

    increment_turn_counter(world_state); advance_scene_clock(world_state)
    world_state["turn_counter"] = int(world_state.get("turn_counter", 0)) + 1
    orchestration = choose_expected_speakers(user_input, world_state, world_state.get("ui_state", {}).get("conversation_mode", "narrative"))

    payload = generate_episode_response(world_state, user_input)
    payload["dialogue"] = sanitize_dialogue(payload.get("dialogue", []), user_input, orchestration)
    maybe_add_recommendation_dialogue(world_state, user_input, payload)
    maybe_create_task_from_input(world_state, user_input)
    _apply_state_updates(world_state, payload.get("state_updates", {}))
    _update_memory_from_dialogue(world_state, payload.get("dialogue", []), user_input)
    _update_fluid_campaign_state(world_state, user_input)
    _update_alert_state(world_state, user_input)
    _handle_reports_and_passive_events(world_state, user_input)
    update_mission_intel(world_state, user_input)
    update_episode_structure(world_state, user_input)
    update_character_arcs(world_state, user_input, payload.get("dialogue", []))
    world_state["timeline"]["current_stardate"] = _advance_stardate(world_state["timeline"]["current_stardate"])

    maybe_enter_combat(world_state)
    extras = []
    for extra in [process_combat_orders(world_state, user_input), [passive_event_to_dialogue(e) for e in process_passive_events(world_state)], maybe_generate_political_event(world_state), (generate_interrupts_v2(world_state) or []) and resolve_interrupts(world_state), resolve_due_tasks(world_state), advance_world_without_player_push(world_state)]:
        if extra:
            extras.extend(extra)

    payload["dialogue"].extend(extras)
    payload["dialogue"] = _filter_new_information_dialogue(world_state, _dedupe_dialogue(payload.get("dialogue", [])))

    _maybe_spawn_dynamic_mission(world_state)
    maybe_generate_decision_matrix(world_state, user_input)

    world_state.setdefault("timeline", {}).setdefault("recent_events", []).append(f"Bridge exchange: {user_input}")
    world_state["timeline"]["recent_events"] = world_state["timeline"]["recent_events"][-30:]
    world_state.setdefault("session_history", []).append({"timestamp": datetime.now().isoformat(timespec="seconds"), "input": user_input, "scene": payload.get("scene_text", ""), "dialogue": payload.get("dialogue", [])})
    world_state["session_history"] = world_state["session_history"][-150:]

    lines = ["### Scene", "", _clean_scene_text(payload.get("scene_text", "")) or "The bridge remains alive with quiet motion and waiting systems.", ""]
    for item in payload.get("dialogue", []):
        lines.append(f"**{item.get('speaker', 'Unknown')}:** {item.get('line', 'Standing by.')}")
        lines.append("")
    lines.append("**Status Update**")
    lines.append(f"- Location: {world_state['timeline'].get('current_location', 'Unknown location')}")
    lines.append(f"- Active thread: {world_state['timeline'].get('active_thread', 'Awaiting developments.')}")
    lines.append(f"- Alert: {world_state.get('command', {}).get('alert_status', 'green').title()} Alert")

    matrix = get_active_decision_matrix(world_state)
    if matrix.get("active"):
        lines.append("")
        lines.extend(_format_decision_matrix_block(matrix))

    output_text = "\n".join(lines)
    world_state.setdefault("ui_state", {})["last_scene_output"] = output_text
    world_state["ui_state"]["last_processed_input"] = user_input
    world_state["ui_state"]["last_error"] = ""
    return output_text, world_state, payload.get("log_summary", f"Bridge exchange recorded: {user_input}")

def import_campaign_notes(world_state: dict, notes_text: str) -> Tuple[dict, str]:
    parsed = parse_notes_to_entries(notes_text)
    if parsed.get("ship_updates"):
        world_state.setdefault("ship", {}).update(parsed["ship_updates"])
    if parsed.get("command_updates"):
        world_state.setdefault("command", {}).update(parsed["command_updates"])
    if parsed.get("timeline_updates"):
        world_state.setdefault("timeline", {}).update(parsed["timeline_updates"])
    ensure_campaign_structures(world_state); ensure_passive_event_state(world_state); ensure_interrupt_state(world_state); ensure_character_arc_state(world_state); ensure_faction_state(world_state); ensure_combat_state(world_state); ensure_mission_intel(world_state); ensure_episode_structure(world_state); ensure_snapshot_state(world_state); ensure_pending_task_state(world_state); ensure_decision_state(world_state)
    world_state.setdefault("ui_state", {})["last_scene_output"] = get_current_briefing(world_state)
    summary_lines = ["### Import Summary"] + [f"- {line}" for line in parsed.get("summary_lines", [])]
    if not parsed.get("summary_lines"):
        summary_lines.append("- Notes were stored, but no structured upgrades were detected.")
    return world_state, "\n".join(summary_lines)
