
from typing import Dict

PHASE_ORDER = [
    "teaser",
    "reveal",
    "complication",
    "escalation",
    "turning_point",
    "resolution"
]


def ensure_episode_structure(world_state: Dict) -> Dict:
    episode = world_state.setdefault("episode_structure", {})
    episode.setdefault("phase", "teaser")
    episode.setdefault("beat", "The situation is just beginning to unfold.")
    episode.setdefault("progress", 0)
    return world_state


def update_episode_structure(world_state: Dict, user_input: str) -> Dict:
    episode = world_state.get("episode_structure", {})
    if not episode:
        return world_state

    episode["progress"] += 1
    current_phase = episode["phase"]

    lowered = user_input.lower()

    # simple progression logic
    if current_phase == "teaser" and episode["progress"] > 2:
        episode["phase"] = "reveal"
        episode["beat"] = "Key details begin to emerge."

    elif current_phase == "reveal" and episode["progress"] > 4:
        episode["phase"] = "complication"
        episode["beat"] = "The situation becomes more complex."

    elif current_phase == "complication" and (
        "enemy" in lowered or "problem" in lowered or episode["progress"] > 6
    ):
        episode["phase"] = "escalation"
        episode["beat"] = "Tension rises and stakes increase."

    elif current_phase == "escalation" and (
        "attack" in lowered or "decision" in lowered or episode["progress"] > 8
    ):
        episode["phase"] = "turning_point"
        episode["beat"] = "A decisive moment shifts the outcome."

    elif current_phase == "turning_point" and episode["progress"] > 10:
        episode["phase"] = "resolution"
        episode["beat"] = "Events begin to resolve."

    return world_state