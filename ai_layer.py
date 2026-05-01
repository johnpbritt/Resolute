import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

from conversation_engine import choose_expected_speakers
from character_evolution import build_recommendation_matrix

MODEL_NAME = "gpt-5.4-mini"
CANON_DOMAINS = [
    "memory-alpha.fandom.com",
    "memory-beta.fandom.com",
]

CANON_TRIGGER_TERMS = {
    "memory alpha", "memory beta", "canon", "background", "lore",
    "species", "class", "stardate", "timeline", "federation", "klingon",
    "romulan", "borg", "vulcan", "cardassian", "dominion", "starfleet",
    "enterprise", "defiant", "voyager", "deep space nine", "ds9",
    "the next generation", "tng", "original series", "tos", "picard",
    "san francisco", "earth", "academy", "headquarters"
}

def _data_dir() -> Path:
    return Path(__file__).resolve().parent / "data"

def _load_json_if_exists(filename: str) -> Dict[str, Any]:
    for path in [_data_dir() / filename, Path(__file__).resolve().parent / filename]:
        if path.exists():
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    return data
            except Exception:
                return {}
    return {}

def load_lore_cache() -> Dict[str, Any]:
    return _load_json_if_exists("lore_cache.json")

def load_chain_of_command() -> Dict[str, Any]:
    return _load_json_if_exists("chain_of_command.json")

def build_system_prompt(world_state: dict, chain_of_command: Optional[Dict[str, Any]], orchestration: Dict[str, Any], recommendation_matrix: Dict[str, str]) -> str:
    target = orchestration.get("target_character")
    expected = orchestration.get("expected_speakers", [])
    mode = orchestration.get("mode", "narrative")
    style = orchestration.get("style", "cinematic, character-driven")
    max_speakers = orchestration.get("max_speakers", 3)

    target_rule = f"\nPrimary addressed character: {target}" if target else ""
    expected_rule = f"\nExpected speakers: {', '.join(expected)}" if expected else ""
    rec_lines = "\n".join([f"- {k}: {v}" for k, v in recommendation_matrix.items()])

    return f"""
You are the narrative intelligence for an ongoing Star Trek-inspired campaign.

Core style rules:
- This must feel like a living episode, not a turn-based game.
- All direct character dialogue must be in first person.
- Dialogue must feel natural, personal, and in-character.
- Keep narration vivid but concise.
- Never present choices like a game menu.
- Maintain continuity with the persistent campaign state.

Conversation orchestration rules:
- Current conversation mode: {mode}.
- Response style should be: {style}.
- If the Admiral addresses a specific character, that character should respond first and primarily.
- Do NOT include the whole bridge unless the situation requires it.
- Default to as few speakers as necessary.
- Maximum dialogue speakers for this response: {max_speakers}.{target_rule}{expected_rule}

Character recommendation rules:
- O'Connell favors initiative and practical action.
- T'Vel favors analysis, precision, and disciplined timing.
- Sol favors synthesis, systems, and probability.
- T'Lan favors strategic framing, authority, and long-view consequences.
- If multiple characters weigh in, their recommendations should differ meaningfully.
- Use these current recommendation biases:
{rec_lines}

Mission intelligence rules:
- Scenes should move the mission forward by adding discoveries, completed actions, unresolved questions, or consequences.
- Avoid repeating the same finding if it is already known.
- Progress should feel cumulative.
- If a character has nothing materially new to add, do not include them.

Output rules:
Return valid JSON with exactly these top-level keys:
scene_text
dialogue
state_updates
log_summary
""".strip()

def build_user_prompt(world_state: dict, user_input: str, lore_context: Optional[str], lore_cache: Dict[str, Any], chain_of_command: Dict[str, Any], orchestration: Dict[str, Any], recommendation_matrix: Dict[str, str]) -> str:
    payload = {
        "player": world_state.get("player", {}),
        "ship": world_state.get("ship", {}),
        "command": world_state.get("command", {}),
        "timeline": world_state.get("timeline", {}),
        "crew": world_state.get("crew", []),
        "relationship_memory": world_state.get("relationship_memory", {}),
        "crew_memory": world_state.get("crew_memory", {}),
        "character_arcs": world_state.get("character_arcs", {}),
        "recommendation_matrix": recommendation_matrix,
        "factions": world_state.get("factions", {}),
        "reputation": world_state.get("reputation", {}),
        "episode_state": world_state.get("episode_state", {}),
        "active_mission_intel": world_state.get("active_mission_intel", {}),
        "persistent_changes": world_state.get("persistent_changes", [])[-10:],
        "consequences": world_state.get("consequences", [])[-10:],
        "combat_state": world_state.get("combat_state", {}),
        "recent_session_history": world_state.get("session_history", [])[-4:],
        "user_input": user_input,
    }
    if lore_cache:
        payload["local_lore_cache"] = lore_cache
    if chain_of_command:
        payload["chain_of_command"] = chain_of_command
    if lore_context:
        payload["canon_reference_context"] = lore_context
    return json.dumps(payload, indent=2, ensure_ascii=False)

def _fallback_payload(user_input: str, orchestration: Dict[str, Any], recommendation_matrix: Dict[str, str]) -> Dict[str, Any]:
    lowered = user_input.lower()
    if any(x in lowered for x in ["what do you recommend", "recommendation", "options", "best course", "advice", "thoughts"]):
        return {
            "scene_text": "The bridge weighs the problem from different angles.",
            "dialogue": [
                {"speaker": "Captain O'Connell", "line": recommendation_matrix.get("Captain O'Connell", "Move the situation forward.")},
                {"speaker": "Commander T'Vel", "line": recommendation_matrix.get("Commander T'Vel", "Refine the picture before acting.")},
                {"speaker": "Sol", "line": recommendation_matrix.get("Sol", "Integrate the available data first.")},
            ],
            "state_updates": {},
            "log_summary": "Bridge recommendations compared."
        }
    return {
        "scene_text": "The bridge responds with quiet efficiency.",
        "dialogue": [{"speaker": "Captain O'Connell", "line": "Understood, Admiral."}],
        "state_updates": {"timeline": {"recent_events_append": [f"Bridge exchange: {user_input}"]}},
        "log_summary": "Bridge exchange recorded."
    }

def _dialogue_is_valid(dialogue: Any) -> bool:
    return isinstance(dialogue, list) and all(isinstance(i, dict) and str(i.get("speaker","")).strip() and str(i.get("line","")).strip() for i in dialogue)

def _should_fetch_canon(user_input: str) -> bool:
    lowered = user_input.lower()
    return any(term in lowered for term in CANON_TRIGGER_TERMS)

def _fetch_canon_context(client, user_input: str) -> Optional[str]:
    try:
        search_prompt = (
            "Use web search only on the allowed domains to gather concise Star Trek background relevant to this query. "
            "Return a short plain-English summary with 3 to 6 bullet points and inline citations. "
            f"Query: {user_input}"
        )
        response = client.responses.create(
            model=MODEL_NAME,
            tools=[{"type": "web_search", "filters": {"allowed_domains": CANON_DOMAINS}}],
            tool_choice="auto",
            include=["web_search_call.action.sources"],
            input=search_prompt,
        )
        text = (response.output_text or "").strip()
        return text if text else None
    except Exception:
        return None

def generate_episode_response(world_state: dict, user_input: str) -> Dict[str, Any]:
    use_api = world_state.get("system_settings", {}).get("use_openai_api", False)
    api_key = os.environ.get("OPENAI_API_KEY")
    lore_cache = load_lore_cache()
    chain_of_command = load_chain_of_command()
    mode = world_state.get("ui_state", {}).get("conversation_mode", "narrative")
    orchestration = choose_expected_speakers(user_input, world_state, mode)
    recommendation_matrix = build_recommendation_matrix(world_state, user_input)

    if not use_api or not api_key:
        return _fallback_payload(user_input, orchestration, recommendation_matrix)

    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        lore_context = _fetch_canon_context(client, user_input) if _should_fetch_canon(user_input) else None
        response = client.responses.create(
            model=MODEL_NAME,
            instructions=build_system_prompt(world_state, chain_of_command, orchestration, recommendation_matrix),
            input=build_user_prompt(world_state, user_input, lore_context, lore_cache, chain_of_command, orchestration, recommendation_matrix),
        )
        payload = json.loads((response.output_text or "").strip())
        if not isinstance(payload, dict):
            return _fallback_payload(user_input, orchestration, recommendation_matrix)
        for key in ["scene_text", "dialogue", "state_updates", "log_summary"]:
            if key not in payload:
                return _fallback_payload(user_input, orchestration, recommendation_matrix)
        if not str(payload.get("scene_text", "")).strip() or not _dialogue_is_valid(payload.get("dialogue")):
            return _fallback_payload(user_input, orchestration, recommendation_matrix)
        return payload
    except Exception:
        return _fallback_payload(user_input, orchestration, recommendation_matrix)
