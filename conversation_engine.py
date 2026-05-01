from __future__ import annotations
from typing import Any, Dict, List, Optional

KNOWN_SPEAKERS = [
    "Admiral T'Lan",
    "Captain O'Connell",
    "Commander T'Vel",
    "Sol",
    "The Conductor",
]

SPEAKER_ALIASES = {
    "o'connell": "Captain O'Connell",
    "oconnell": "Captain O'Connell",
    "captain o'connell": "Captain O'Connell",
    "captain oconnell": "Captain O'Connell",
    "t'vel": "Commander T'Vel",
    "tvel": "Commander T'Vel",
    "commander t'vel": "Commander T'Vel",
    "commander tvel": "Commander T'Vel",
    "sol": "Sol",
    "admiral t'lan": "Admiral T'Lan",
    "admiral tlan": "Admiral T'Lan",
    "t'lan": "Admiral T'Lan",
    "tlan": "Admiral T'Lan",
    "conductor": "The Conductor",
    "computer": "Sol",
}

MODE_DEFAULTS = {
    "bridge": {"min_speakers": 1, "max_speakers": 2, "style": "brief, tactical, immediate"},
    "narrative": {"min_speakers": 1, "max_speakers": 3, "style": "cinematic, character-driven"},
    "diplomatic": {"min_speakers": 2, "max_speakers": 4, "style": "measured, political, conversational"},
}

def detect_addressed_character(user_input: str) -> Optional[str]:
    lowered = user_input.lower().strip()
    for alias, speaker in SPEAKER_ALIASES.items():
        if lowered.startswith(alias) or f"{alias}," in lowered or f"{alias} " in lowered:
            return speaker
    return None

def detect_mode(user_input: str, world_state: Dict[str, Any]) -> str:
    lowered = user_input.lower()
    explicit = world_state.get("ui_state", {}).get("conversation_mode", "")
    if explicit in MODE_DEFAULTS:
        return explicit

    if any(x in lowered for x in ["negotiate", "mediate", "conference", "delegate", "diplomatic"]):
        return "diplomatic"
    if any(x in lowered for x in ["red alert", "status", "scan", "course", "weapons", "shields", "report"]):
        return "bridge"
    return "narrative"

def choose_expected_speakers(user_input: str, world_state: Dict[str, Any], mode: str) -> Dict[str, Any]:
    target = detect_addressed_character(user_input)
    expected: List[str] = []
    lowered = user_input.lower()

    if target:
        expected.append(target)

    # Add domain-specific secondaries only when needed
    if any(x in lowered for x in ["scan", "analyze", "analyse", "sensor", "probability", "anomaly"]):
        if "Commander T'Vel" not in expected:
            expected.append("Commander T'Vel")
        if "Sol" not in expected and mode != "bridge":
            expected.append("Sol")

    if any(x in lowered for x in ["status", "fleet", "formation", "task force", "orders", "mission"]):
        if "Captain O'Connell" not in expected:
            expected.append("Captain O'Connell")

    if any(x in lowered for x in ["computer", "sol", "calculate", "projection"]):
        if "Sol" not in expected:
            expected.append("Sol")

    if any(x in lowered for x in ["admiral t'lan", "starfleet command", "orders from starfleet", "new orders"]):
        if "Admiral T'Lan" not in expected:
            expected.append("Admiral T'Lan")

    # Fallback based on mode
    if not expected:
        if mode == "bridge":
            expected = ["Captain O'Connell"]
        elif mode == "diplomatic":
            expected = ["Captain O'Connell", "Commander T'Vel"]
        else:
            expected = ["Captain O'Connell"]

    defaults = MODE_DEFAULTS.get(mode, MODE_DEFAULTS["narrative"])
    return {
        "target_character": target,
        "expected_speakers": expected[:defaults["max_speakers"]],
        "mode": mode,
        "min_speakers": defaults["min_speakers"],
        "max_speakers": defaults["max_speakers"],
        "style": defaults["style"],
    }

def sanitize_dialogue(
    dialogue: Any,
    user_input: str,
    orchestration: Dict[str, Any],
) -> List[Dict[str, str]]:
    expected = orchestration.get("expected_speakers", [])
    max_speakers = orchestration.get("max_speakers", 2)
    target = orchestration.get("target_character")

    fallback_lines = {
        "Admiral T'Lan": "I am monitoring the situation. Proceed with clarity and keep me informed.",
        "Captain O'Connell": "I'm with you, Admiral. Give me the shape of the problem and I'll make it move.",
        "Commander T'Vel": "I am ready with the analysis.",
        "Sol": "I'm monitoring the ship and standing by.",
        "The Conductor": "I am listening, and I will speak if the silence has meaning.",
    }

    repaired: List[Dict[str, str]] = []

    if isinstance(dialogue, list):
        for item in dialogue:
            if not isinstance(item, dict):
                continue
            speaker = str(item.get("speaker", "")).strip()
            line = str(item.get("line", "")).strip()
            if not speaker:
                continue
            if not line:
                line = fallback_lines.get(speaker, "Standing by.")
            repaired.append({"speaker": speaker, "line": line})

    # Prefer targeted speaker when user addressed one person
    if target:
        targeted = [d for d in repaired if d["speaker"] == target]
        if targeted:
            repaired = targeted + [d for d in repaired if d["speaker"] != target]

    # Keep only speakers that make sense, unless none of expected appear
    if expected:
        filtered = [d for d in repaired if d["speaker"] in expected]
        if filtered:
            repaired = filtered

    # Add missing expected speakers if too sparse
    existing_names = [d["speaker"] for d in repaired]
    for speaker in expected:
        if len(repaired) >= max_speakers:
            break
        if speaker not in existing_names:
            repaired.append({"speaker": speaker, "line": fallback_lines.get(speaker, "Standing by.")})

    if not repaired:
        repaired = [{"speaker": s, "line": fallback_lines.get(s, "Standing by.")} for s in expected[:max_speakers]]

    return repaired[:max_speakers]
