def ensure_passive_event_state(world_state):
    world_state.setdefault("passive_events", [])
    world_state.setdefault("turn_counter", 0)
    return world_state


def queue_passive_event(world_state, event):
    ensure_passive_event_state(world_state)

    event.setdefault("delay_turns", 1)
    event["status"] = "queued"

    world_state["passive_events"].append(event)

    return world_state


def increment_turn_counter(world_state):
    ensure_passive_event_state(world_state)
    world_state["turn_counter"] += 1
    return world_state


def process_passive_events(world_state):

    resolved = []
    remaining = []

    for event in world_state.get("passive_events", []):

        event["delay_turns"] -= 1

        if event["delay_turns"] <= 0:
            resolved.append(event)
        else:
            remaining.append(event)

    world_state["passive_events"] = remaining

    return resolved


def passive_event_to_dialogue(event):
    return {
        "speaker": event.get("speaker", "Sol"),
        "line": event.get("line", "I have an update.")
    }