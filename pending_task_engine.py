from __future__ import annotations
from typing import Dict, List, Any
import random

def ensure_pending_task_state(world_state: Dict) -> Dict:
    world_state.setdefault("pending_tasks", [])
    world_state.setdefault("task_resolution_history", [])
    return world_state

def _next_task_id(world_state: Dict) -> str:
    ensure_pending_task_state(world_state)
    return f"TASK-{len(world_state['pending_tasks']) + len(world_state['task_resolution_history']) + 1:04d}"

def queue_pending_task(world_state: Dict, assigned_to: str, description: str, result_type: str, completion_turns: int = 1, urgency: str = "normal", can_interrupt: bool = True, metadata: Dict[str, Any] | None = None) -> Dict:
    ensure_pending_task_state(world_state)
    turn = int(world_state.get("turn_counter", 0))
    task = {
        "task_id": _next_task_id(world_state),
        "assigned_to": assigned_to,
        "description": description,
        "result_type": result_type,
        "start_turn": turn,
        "completion_turn": turn + max(1, int(completion_turns)),
        "urgency": urgency,
        "can_interrupt": can_interrupt,
        "metadata": metadata or {},
        "status": "pending",
    }
    world_state["pending_tasks"].append(task)
    world_state["pending_tasks"] = world_state["pending_tasks"][-30:]
    return world_state

def maybe_create_task_from_input(world_state: Dict, user_input: str) -> Dict:
    ensure_pending_task_state(world_state)
    lowered = user_input.lower()
    already_pending = {(t.get("assigned_to", ""), t.get("result_type", "")) for t in world_state["pending_tasks"]}

    if any(x in lowered for x in ["analyze", "analyse", "scan", "trace", "locate source", "determine origin"]):
        if ("Commander T'Vel", "analysis_report") not in already_pending:
            queue_pending_task(world_state, "Commander T'Vel", "Deep analysis of signal architecture and origin.", "analysis_report", 1, "high", True)

    if any(x in lowered for x in ["probability", "projection", "calculate odds"]):
        if ("Sol", "probability_report") not in already_pending:
            queue_pending_task(world_state, "Sol", "Run probability engine across current scenario.", "probability_report", 1, "normal", True)

    if any(x in lowered for x in ["report to starfleet", "inform starfleet", "inform admiral t'lan", "report this to admiral t'lan"]):
        if ("Captain O'Connell", "command_report") not in already_pending:
            queue_pending_task(world_state, "Captain O'Connell", "Route formal report to Starfleet Command and Admiral T'Lan.", "command_report", 1, "normal", True)

    if any(x in lowered for x in ["aries", "investigate perimeter", "brisbane", "meridian", "wraith", "scout"]):
        queue_pending_task(world_state, "Task Force Unit", f"Detached unit action: {user_input}", "detached_ship_report", 2, "normal", True, {"source_input": user_input})

    if any(x in lowered for x in ["away team", "send team", "dispatch team", "board", "land party"]):
        queue_pending_task(world_state, "Away Team", f"Field operation underway: {user_input}", "away_team_report", 2, "high", True)

    return world_state

def _resolve_task_to_dialogue(world_state: Dict, task: Dict) -> List[Dict[str, str]]:
    result_type = task.get("result_type", "")
    mission = world_state.get("active_mission_intel", {})

    if result_type == "analysis_report":
        if mission:
            mission.setdefault("discoveries", [])
            if "Containment architecture identified" not in mission["discoveries"]:
                mission["discoveries"].append("Containment architecture identified")
            mission.setdefault("threads", [])
            if "What is being contained?" not in mission["threads"]:
                mission["threads"].append("What is being contained?")
        return [{"speaker": "Commander T'Vel", "line": "I have the analysis. The signal is not behaving like an ordinary beacon. It is being shaped by a containment architecture stretched across multiple realities."}]

    if result_type == "probability_report":
        if mission:
            mission.setdefault("discoveries", [])
            if "Deliberate control pattern confirmed" not in mission["discoveries"]:
                mission["discoveries"].append("Deliberate control pattern confirmed")
        return [{"speaker": "Sol", "line": "I've completed the probability sweep. The strongest surviving outcomes indicate deliberate control, not random instability. Someone or something is managing the pattern."}]

    if result_type == "command_report":
        return [
            {"speaker": "Captain O'Connell", "line": "I've routed the report, Admiral."},
            {"speaker": "Admiral T'Lan", "line": "Report received. Continue the operation and preserve your initiative unless the strategic frame changes."},
        ]

    if result_type == "detached_ship_report":
        variant = random.choice([
            "The detached ship has reached its assigned position and is reporting intermittent sensor distortion at the edge of the corridor.",
            "The detached ship is in position. They are not seeing open hostility, but local telemetry is refusing to agree with itself.",
            "The detached ship reports a stable perimeter for now, but there is structured interference farther in.",
        ])
        if mission:
            mission.setdefault("completed", [])
            mission["completed"].append("Detached ship report received")
        return [{"speaker": "Sol", "line": variant}]

    if result_type == "away_team_report":
        variant = random.choice([
            "The away team has checked in. They are seeing the same layered geometry from inside the field, and it looks engineered.",
            "The away team reports that the local distortion is not random. It has anchor points.",
            "The away team confirms the structure is behaving like a lock rather than a gateway.",
        ])
        if mission:
            mission.setdefault("discoveries", [])
            if "Away team confirmed engineered structure" not in mission["discoveries"]:
                mission["discoveries"].append("Away team confirmed engineered structure")
        return [{"speaker": "Captain O'Connell", "line": variant}]

    return [{"speaker": task.get("assigned_to", "Computer"), "line": f"Task complete: {task.get('description', 'Unknown task.')}"}]

def resolve_due_tasks(world_state: Dict) -> List[Dict[str, str]]:
    ensure_pending_task_state(world_state)
    turn = int(world_state.get("turn_counter", 0))
    remaining = []
    dialogue: List[Dict[str, str]] = []

    for task in world_state["pending_tasks"]:
        if task.get("completion_turn", 999999) <= turn:
            task["status"] = "complete"
            dialogue.extend(_resolve_task_to_dialogue(world_state, task))
            world_state["task_resolution_history"].append(task)
        else:
            remaining.append(task)

    world_state["pending_tasks"] = remaining[-30:]
    world_state["task_resolution_history"] = world_state["task_resolution_history"][-50:]
    return dialogue

def advance_world_without_player_push(world_state: Dict) -> List[Dict[str, str]]:
    ensure_pending_task_state(world_state)
    mission = world_state.get("active_mission_intel", {})
    timeline = world_state.setdefault("timeline", {})
    thread = timeline.get("active_thread", "")
    dialogue: List[Dict[str, str]] = []

    if mission:
        beat_count = len(mission.get("scene_beats", []))
        if beat_count > 0 and beat_count % 3 == 0:
            dialogue.append({"speaker": "Sol", "line": "The broader pattern is still evolving while we work. Nothing here is truly holding still."})

    if world_state.get("combat_state", {}).get("active"):
        dialogue.append({"speaker": "Sol", "line": "The tactical situation is continuing to evolve even without a new helm order."})

    if "reality" in thread.lower() or "corridor" in thread.lower():
        if random.random() < 0.35:
            dialogue.append({"speaker": "Commander T'Vel", "line": "The field just shifted again. We are no longer looking at a static phenomenon."})

    return dialogue
