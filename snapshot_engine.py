from typing import Dict, List, Optional
import copy
from datetime import datetime


def ensure_snapshot_state(world_state: Dict) -> Dict:
    world_state.setdefault("snapshots", [])
    return world_state


def create_command_snapshot(world_state: Dict) -> str:
    ensure_snapshot_state(world_state)

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    name = f"Resolute-{timestamp}"

    snapshot = {
        "name": name,
        "state": copy.deepcopy(world_state),
        "created": timestamp,
    }

    world_state["snapshots"].append(snapshot)
    world_state["snapshots"] = world_state["snapshots"][-10:]
    return name


def list_command_snapshots(world_state: Dict) -> List[str]:
    ensure_snapshot_state(world_state)
    return [snap.get("name", "Unknown Snapshot") for snap in world_state["snapshots"]]


def restore_previous_snapshot(world_state: Dict) -> Optional[Dict]:
    ensure_snapshot_state(world_state)

    if not world_state["snapshots"]:
        return None

    snapshot = world_state["snapshots"][-1]
    restored = copy.deepcopy(snapshot["state"])
    ensure_snapshot_state(restored)
    return restored


def restore_named_snapshot(world_state: Dict, name: str) -> Optional[Dict]:
    ensure_snapshot_state(world_state)

    target = name.strip().lower()
    for snap in reversed(world_state["snapshots"]):
        snap_name = str(snap.get("name", "")).strip().lower()
        if snap_name == target:
            restored = copy.deepcopy(snap["state"])
            ensure_snapshot_state(restored)
            return restored

    return None