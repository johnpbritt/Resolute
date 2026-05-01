from __future__ import annotations
from typing import Tuple
from mission_generator import generate_starfleet_event, generate_mission
from campaign_state import ensure_campaign_structures, start_mission, get_active_mission


def _next_episode_number(world_state: dict) -> int:
    episodes = world_state.get("episodes", [])
    return len(episodes) + 1


def start_new_episode(world_state: dict) -> Tuple[dict, str]:
    ensure_campaign_structures(world_state)
    episode_number = _next_episode_number(world_state)

    event = generate_starfleet_event()
    mission = generate_mission(
        event,
        episode_number,
        persistent_changes=world_state.get("persistent_changes", [])
    )

    episode_entry = {
        "episode_number": episode_number,
        "title": mission["title"],
        "premise": mission["premise"],
        "status": "active",
        "category": mission.get("category", "Unknown"),
        "mission_code": mission.get("mission_code", f"TFR-{episode_number:03d}"),
    }

    world_state.setdefault("episodes", []).append(episode_entry)
    start_mission(world_state, mission)

    summary = (
        f"Episode {episode_number}: {mission['title']}\n"
        f"Category: {mission.get('category', 'Unknown')}\n"
        f"Starfleet Event: {mission.get('event', 'Unknown event')}\n"
        f"Mission Code: {mission.get('mission_code', f'TFR-{episode_number:03d}')}\n"
        f"Premise: {mission.get('premise', 'No premise available.')}\n"
        f"Orders: {mission.get('orders', 'Pending orders')}\n"
        f"Location: {mission.get('location', 'Unknown location')}\n"
        f"Stakes: {mission.get('stakes', 'Unknown stakes')}"
    )
    return world_state, summary


def get_episode_summary(world_state: dict) -> str:
    ensure_campaign_structures(world_state)
    episodes = world_state.get("episodes", [])
    current_mission = get_active_mission(world_state)

    if not episodes:
        return "_No episode initialized yet. Click **Start New Episode**._"

    current = episodes[-1]
    if current_mission:
        return (
            f"**Episode {current.get('episode_number', '?')}: {current.get('title', 'Untitled Episode')}**  \n"
            f"Category: {current.get('category', 'Unknown')}  \n"
            f"Mission: {current_mission.get('mission_code', 'N/A')}  \n"
            f"{current.get('premise', 'No premise available.')}  \n"
            f"Orders: {current_mission.get('orders', 'Pending')}  \n"
            f"Status: {current_mission.get('status', 'assigned')}"
        )

    return (
        f"**Episode {current.get('episode_number', '?')}: {current.get('title', 'Untitled Episode')}**  \n"
        f"{current.get('premise', 'No premise available.')}  \n"
        f"Status: Between missions"
    )
