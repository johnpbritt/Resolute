import random
from typing import Dict, List

MISSION_TEMPLATES: List[Dict] = [
    {
        "category": "Diplomatic",
        "title": "Silent Border Petition",
        "trigger_keywords": ["petition", "border", "refugees"],
        "premise": "A frontier colony requests Starfleet arbitration after a disputed border shift leaves both sides on the verge of mobilization.",
        "stakes": "Failure could destabilize an entire sector and damage postwar trust.",
        "location": "Outer diplomatic corridor",
        "orders": "Prevent escalation, establish facts, and keep the peace.",
    },
    {
        "category": "Scientific",
        "title": "Probability Shear",
        "trigger_keywords": ["anomaly", "probability", "sensor ghost"],
        "premise": "A region of space is behaving unpredictably across multiple realities, and vessel telemetry no longer agrees with itself.",
        "stakes": "Navigation routes and local colonies may be at risk if the phenomenon spreads.",
        "location": "Galactic boundary region",
        "orders": "Investigate, classify, and contain the anomaly if possible.",
    },
    {
        "category": "Reconnaissance",
        "title": "Quiet Sector Recon",
        "trigger_keywords": ["silence", "missing", "dead zone"],
        "premise": "A normally active sector has gone completely silent without any obvious sign of attack.",
        "stakes": "An unseen power shift could threaten trade and regional security.",
        "location": "Trade corridor Theta-9",
        "orders": "Investigate quietly and report before provoking unknown actors.",
    },
    {
        "category": "Humanitarian",
        "title": "Aftershock Relief",
        "trigger_keywords": ["evacuation", "infrastructure collapse", "medical emergency"],
        "premise": "A member world is experiencing cascading infrastructure failures and requires coordinated relief support.",
        "stakes": "Millions may be endangered if logistics fail.",
        "location": "Planetary high orbit relief perimeter",
        "orders": "Coordinate relief, stabilize the situation, and preserve civil order.",
    },
]

STARFLEET_EVENTS: List[Dict] = [
    {"headline": "Starfleet Command reports unusual silence in a trade corridor.", "signals": ["silence"]},
    {"headline": "Federation Science flags contradictory sensor states near the border.", "signals": ["anomaly", "sensor ghost"]},
    {"headline": "A frontier sector requests immediate neutral intervention.", "signals": ["border", "petition"]},
    {"headline": "Starfleet Medical requests task force logistics support.", "signals": ["medical emergency", "evacuation"]},
]

def generate_starfleet_event() -> Dict:
    return random.choice(STARFLEET_EVENTS)

def generate_mission(event: Dict, episode_number: int, persistent_changes: List[str] | None = None) -> Dict:
    signals = set(event.get("signals", []))
    best = None
    best_score = -1

    for mission in MISSION_TEMPLATES:
        score = len(signals.intersection(set(mission.get("trigger_keywords", []))))
        if score > best_score:
            best = mission
            best_score = score

    mission = dict(best or random.choice(MISSION_TEMPLATES))
    mission["mission_code"] = f"TFR-{episode_number:03d}"
    mission["event"] = event.get("headline", "Starfleet has new orders.")
    mission["command_source"] = "Admiral T'Lan via Starfleet Command"
    mission["persistent_context"] = persistent_changes or []
    return mission
