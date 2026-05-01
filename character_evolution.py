from __future__ import annotations
from typing import Dict, List

TRACKED_CHARACTERS = [
    "Captain O'Connell",
    "Commander T'Vel",
    "Sol",
    "Admiral T'Lan",
]

DEFAULT_TRAITS = {
    "Captain O'Connell": {
        "trust": 70,
        "friction": 20,
        "adaptation": 50,
        "decision_bias": "initiative",
        "recommendation_style": "bold, practical, forward-leaning",
    },
    "Commander T'Vel": {
        "trust": 72,
        "friction": 18,
        "adaptation": 48,
        "decision_bias": "analysis",
        "recommendation_style": "precise, evidence-based, disciplined",
    },
    "Sol": {
        "trust": 80,
        "friction": 8,
        "adaptation": 65,
        "decision_bias": "probability",
        "recommendation_style": "integrative, probabilistic, systems-oriented",
    },
    "Admiral T'Lan": {
        "trust": 68,
        "friction": 15,
        "adaptation": 42,
        "decision_bias": "strategy",
        "recommendation_style": "strategic, restrained, authority-conscious",
    },
}


def ensure_character_arc_state(world_state: Dict) -> Dict:
    arcs = world_state.setdefault("character_arcs", {})
    for name in TRACKED_CHARACTERS:
        arcs.setdefault(name, DEFAULT_TRAITS.get(name, {}).copy())
    return world_state


def _clamp(value: int, low: int = 0, high: int = 100) -> int:
    return max(low, min(high, value))


def update_character_arcs(world_state: Dict, user_input: str, dialogue: List[Dict]) -> Dict:
    ensure_character_arc_state(world_state)
    lowered = user_input.lower()
    arcs = world_state["character_arcs"]

    risky = any(x in lowered for x in ["go in blind", "no scans", "take us in", "full power", "attack", "press on", "close range"])
    analytical = any(x in lowered for x in ["analyze", "analyse", "scan", "probability", "evaluate", "compare"])
    diplomatic = any(x in lowered for x in ["negotiate", "hail", "mediate", "talk to", "report", "inform starfleet"])
    compassionate = any(x in lowered for x in ["rescue", "evacuate", "protect civilians", "medical", "relief"])
    disciplined = any(x in lowered for x in ["hold position", "wait", "maintain posture", "monitor", "stand down"])
    tactical = any(x in lowered for x in ["weapons", "shields", "jam", "decoy", "evasive", "target"])

    if risky:
        arcs["Captain O'Connell"]["trust"] = _clamp(arcs["Captain O'Connell"]["trust"] + 1)
        arcs["Commander T'Vel"]["friction"] = _clamp(arcs["Commander T'Vel"]["friction"] + 2)
        arcs["Commander T'Vel"]["adaptation"] = _clamp(arcs["Commander T'Vel"]["adaptation"] + 1)

    if analytical:
        arcs["Commander T'Vel"]["trust"] = _clamp(arcs["Commander T'Vel"]["trust"] + 1)
        arcs["Sol"]["trust"] = _clamp(arcs["Sol"]["trust"] + 1)

    if diplomatic:
        arcs["Admiral T'Lan"]["trust"] = _clamp(arcs["Admiral T'Lan"]["trust"] + 1)
        arcs["Captain O'Connell"]["adaptation"] = _clamp(arcs["Captain O'Connell"]["adaptation"] + 1)

    if compassionate:
        arcs["Captain O'Connell"]["trust"] = _clamp(arcs["Captain O'Connell"]["trust"] + 1)
        arcs["Sol"]["adaptation"] = _clamp(arcs["Sol"]["adaptation"] + 1)

    if disciplined:
        arcs["Admiral T'Lan"]["trust"] = _clamp(arcs["Admiral T'Lan"]["trust"] + 1)
        arcs["Commander T'Vel"]["trust"] = _clamp(arcs["Commander T'Vel"]["trust"] + 1)

    if tactical:
        arcs["Captain O'Connell"]["adaptation"] = _clamp(arcs["Captain O'Connell"]["adaptation"] + 1)
        arcs["Sol"]["adaptation"] = _clamp(arcs["Sol"]["adaptation"] + 1)

    world_state.setdefault("timeline", {}).setdefault("recent_events", []).append("Character relationships adjusted through command style.")
    world_state["timeline"]["recent_events"] = world_state["timeline"]["recent_events"][-30:]
    return world_state


def get_character_arc_summary(world_state: Dict) -> Dict:
    ensure_character_arc_state(world_state)
    return world_state.get("character_arcs", {})


def build_recommendation_matrix(world_state: Dict, user_input: str) -> Dict[str, str]:
    ensure_character_arc_state(world_state)
    arcs = world_state["character_arcs"]
    lowered = user_input.lower()

    context = "general"
    if any(x in lowered for x in ["threat", "hostile", "enemy", "attack", "weapons", "red alert", "combat"]):
        context = "tactical"
    elif any(x in lowered for x in ["anomaly", "signal", "scan", "analyze", "analyse", "probability", "sensor"]):
        context = "analysis"
    elif any(x in lowered for x in ["hail", "talk", "negotiate", "mediate", "channel", "report"]):
        context = "diplomatic"

    matrix: Dict[str, str] = {}

    o = arcs["Captain O'Connell"]
    t = arcs["Commander T'Vel"]
    s = arcs["Sol"]
    a = arcs["Admiral T'Lan"]

    if context == "tactical":
        matrix["Captain O'Connell"] = "Press the initiative, tighten the engagement envelope, and act before the other side dictates the tempo."
        matrix["Commander T'Vel"] = "Delay direct escalation until target behavior is characterized; precision now will reduce strategic cost later."
        matrix["Sol"] = "Compare immediate action versus controlled delay; optimize for survivability and decision quality."
        matrix["Admiral T'Lan"] = "Preserve authority, deny the opponent leverage, and avoid committing more force than the moment requires."
    elif context == "analysis":
        matrix["Captain O'Connell"] = "Get enough data to act, then move. Certainty is useful, but only until it starts costing time."
        matrix["Commander T'Vel"] = "Deepen the scan, isolate the pattern, and do not confuse incomplete knowledge with actionable clarity."
        matrix["Sol"] = "Fuse all available inputs and rank outcomes by confidence rather than intuition."
        matrix["Admiral T'Lan"] = "Determine what matters strategically, not merely what is interesting scientifically."
    elif context == "diplomatic":
        matrix["Captain O'Connell"] = "Keep the channel open, but do not surrender initiative for the sake of politeness."
        matrix["Commander T'Vel"] = "Clarify intent before committing to interpretation."
        matrix["Sol"] = "Model response paths and identify the least destabilizing opening."
        matrix["Admiral T'Lan"] = "Preserve institutional freedom of action while extracting usable intent."
    else:
        matrix["Captain O'Connell"] = "Move the situation forward."
        matrix["Commander T'Vel"] = "Refine the picture before acting blindly."
        matrix["Sol"] = "Integrate the shipwide data first."
        matrix["Admiral T'Lan"] = "Keep the larger strategic frame in view."

    # Small adaptive tilt based on trust/friction
    if o["trust"] >= 75:
        matrix["Captain O'Connell"] += " I trust your instinct when the window is narrow."
    if t["friction"] >= 22:
        matrix["Commander T'Vel"] += " I would prefer not to compress the decision cycle unnecessarily."
    if s["trust"] >= 85:
        matrix["Sol"] += " I can support a more aggressive recommendation if you want faster commitment."
    if a["trust"] >= 72:
        matrix["Admiral T'Lan"] += " I am content to let you exercise field judgment unless the strategic frame changes."

    return matrix
