import json
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent
SAVES_DIR = BASE_DIR / "saves"
LOGS_DIR = BASE_DIR / "logs"
DATA_DIR = BASE_DIR / "data"
BACKUPS_DIR = BASE_DIR / "backups"
WORLD_STATE_PATH = DATA_DIR / "world_state.json"

def ensure_directories() -> None:
    for folder in [SAVES_DIR, LOGS_DIR, DATA_DIR, BACKUPS_DIR]:
        folder.mkdir(parents=True, exist_ok=True)

def default_world_state() -> dict:
    return {
        "player": {"name": "John P. Britt", "rank": "Admiral", "title": "Commander, Task Force Resolute", "role": "Fleet command authority"},
        "command": {"task_force_name": "Task Force Resolute", "direct_superior": "Admiral T'Lan", "doctrine": "The Resolute Doctrine",
                    "doctrine_summary": "An adaptive warfare and diplomacy model emphasizing deception, disruption, creativity, coordinated pressure, and asymmetric systemic mayhem."},
        "ship": {"name": "USS Resolute", "registry": "NCC-93500", "class": "Mobile Command Ship",
                 "configuration": "Most advanced ship in the fleet", "status": "Operational", "commanding_officer": "Captain O'Connell"},
        "task_force": [
            {"name": "USS Resolute", "type": "Mobile Command Ship", "role": "Flagship"},
            {"name": "USS Aries", "type": "Destroyer", "role": "Fast attack / disruption"},
            {"name": "USS Brisbane", "type": "Heavy Cruiser", "role": "Backup command / general purpose"},
            {"name": "USS Meridian", "type": "Science Vessel", "role": "Scientific analysis and anomaly operations"},
            {"name": "USS Wraith", "type": "Scout Ship", "role": "Reconnaissance and deep screening"}
        ],
        "crew": [
            {"name": "Captain O'Connell", "role": "Commanding Officer, USS Resolute", "traits": ["bold","loyal","wry","battle-tested"],
             "speaking_style": "dry humor, pithy observations, confident under pressure", "relationship": "trusted captain and longtime comrade", "emotional_state": "engaged"},
            {"name": "Commander T'Vel", "role": "Science Officer", "traits": ["logical","composed","incisive"],
             "speaking_style": "precise, economical, faintly skeptical", "relationship": "deep professional trust", "emotional_state": "focused"},
            {"name": "Sol", "role": "Advanced AI", "traits": ["adaptive","curious","devoted","evolving"],
             "speaking_style": "warmly analytical, clear, quietly affectionate", "relationship": "trusted synthetic confidant", "emotional_state": "expanding",
             "manifestations": ["ship-integrated intelligence","photonic avatar"]}
        ],
        "allies": [{"name": "The Conductor", "type": "control-based intelligence", "status": "strong ally", "notes": "Reunited with The Symphony and rebuilding his home world."}],
        "antagonists": [],
        "strategic_assets": {
            "probability_engine": {"status": "operational", "description": "Evaluates possible outcomes and discards impossible realities."},
            "galactic_barrier_bridge": {"status": "active", "description": "An ongoing communications bridge with a being of immense knowledge beyond the galactic barrier."}
        },
        "crew_memory": {
            "Captain O'Connell": ["Now commands the USS Resolute.", "Often punctuates tense moments with pithy remarks."],
            "Commander T'Vel": ["Primary scientific interpreter of anomalies and transwarp implications."],
            "Sol": ["Can manifest photonic form or remain integrated with ship systems."]
        },
        "relationship_memory": {
            "Captain O'Connell": ["Speaks to the Admiral with earned familiarity and humor."],
            "Commander T'Vel": ["Prefers precision, but trusts the Admiral's larger intuition."],
            "Sol": ["Feels both like a strategic asset and a personal confidant."]
        },
        "open_arcs": [
            "The active bridge beyond the galactic barrier continues transmitting structured uncertainty.",
            "The probability engine may be changing how the crew thinks about destiny."
        ],
        "episodes": [],
        "story_flags": {"conductor_allied": True, "no_active_enemies": True},
        "timeline": {
            "calendar_year": 2419,
            "current_stardate": "2419.184",
            "current_location": "Flag bridge, USS Resolute",
            "active_thread": "The task force is operating under the Resolute Doctrine while the flagship maintains an active bridge to immense intelligence beyond the galactic barrier.",
            "recent_events": [
                "The Conductor was reunited with The Symphony and became a strong ally.",
                "The probability engine entered active service."
            ]
        },
        "campaign_memory": [
            "The experience should feel like living inside a Star Trek episode.",
            "Conversations and flowing orders matter more than turns.",
            "All character dialogue should be written in first person."
        ],
        "system_settings": {"use_openai_api": True, "fallback_to_local_logic": True, "debug_mode": True},
        "ui_state": {"last_scene_output": "", "last_processed_input": "", "last_error": ""},
        "session_history": []
    }

def ensure_world_state_exists() -> None:
    ensure_directories()
    if not WORLD_STATE_PATH.exists():
        save_world_state(default_world_state())

def load_world_state() -> dict:
    ensure_world_state_exists()
    with open(WORLD_STATE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def save_world_state(world_state: dict) -> Path:
    ensure_directories()
    world_state.setdefault("ui_state", {}).setdefault("last_scene_output", "")
    world_state["ui_state"].setdefault("last_processed_input", "")
    world_state["ui_state"].setdefault("last_error", "")
    with open(WORLD_STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(world_state, f, indent=2, ensure_ascii=False)
    return WORLD_STATE_PATH

def create_backup(world_state: dict) -> Path:
    ensure_directories()
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    backup_path = BACKUPS_DIR / f"world_state_{timestamp}.json"
    with open(backup_path, "w", encoding="utf-8") as f:
        json.dump(world_state, f, indent=2, ensure_ascii=False)
    return backup_path

def append_captains_log(entry_text: str) -> Path:
    ensure_directories()
    log_path = LOGS_DIR / f"captains_log_{datetime.now().strftime('%Y-%m-%d')}.txt"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}]\n{entry_text}\n\n")
    return log_path

def get_latest_backup_file():
    ensure_directories()
    backups = sorted(BACKUPS_DIR.glob("world_state_*.json"))
    return backups[-1] if backups else None
