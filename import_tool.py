def parse_notes_to_entries(notes_text: str) -> dict:
    return {
        "ship_updates": {},
        "command_updates": {},
        "timeline_updates": {},
        "crew_updates": [],
        "task_force_updates": [],
        "campaign_memory": [],
        "discoveries": [],
        "recent_events": [],
        "allies_updates": [],
        "antagonists_clear": False,
        "strategic_assets_updates": {},
        "relationship_memory_updates": {},
        "summary_lines": []
    }
