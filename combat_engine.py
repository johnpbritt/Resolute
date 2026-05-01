from __future__ import annotations
from typing import Dict, List


DEFAULT_COMBAT_STATE = {
    "active": False,
    "range_band": "long",
    "weapons_hot": False,
    "evasive": False,
    "target": "",
    "enemy_name": "",
    "enemy_shields": 100,
    "enemy_hull": 100,
    "jam_active": False,
    "decoy_deployed": False,
    "tractor_lock": False,
    "fleet_split": False,
    "shield_facings": {
        "front": 100,
        "rear": 100,
        "port": 100,
        "starboard": 100,
    },
    "target_subsystem": "",
}


def ensure_combat_state(world_state: Dict) -> Dict:
    combat = world_state.setdefault("combat_state", {})
    for key, value in DEFAULT_COMBAT_STATE.items():
        if key not in combat:
            combat[key] = value.copy() if isinstance(value, dict) else value

    combat.setdefault("shield_facings", {}).setdefault("front", 100)
    combat.setdefault("shield_facings", {}).setdefault("rear", 100)
    combat.setdefault("shield_facings", {}).setdefault("port", 100)
    combat.setdefault("shield_facings", {}).setdefault("starboard", 100)
    return world_state


def maybe_enter_combat(world_state: Dict) -> Dict:
    ensure_combat_state(world_state)
    threats = world_state.get("threat_contacts", [])
    combat = world_state["combat_state"]

    if threats and not combat["active"]:
        threat = threats[-1]
        enemy_name = threat.get("name", "Unknown Hostile")
        combat.update({
            "active": True,
            "enemy_name": enemy_name,
            "target": enemy_name,
            "weapons_hot": False,
            "range_band": "long",
            "enemy_shields": 100,
            "enemy_hull": 100,
            "jam_active": False,
            "decoy_deployed": False,
            "tractor_lock": False,
            "fleet_split": False,
            "target_subsystem": "",
        })
        combat["shield_facings"] = {
            "front": 100,
            "rear": 100,
            "port": 100,
            "starboard": 100,
        }
        world_state.setdefault("command", {})["alert_status"] = "red"
        world_state.setdefault("timeline", {}).setdefault("recent_events", []).append(
            f"Combat posture initiated against {enemy_name}."
        )
    return world_state


def _average_shields(combat: Dict) -> int:
    facings = combat.get("shield_facings", {})
    if not facings:
        return 0
    vals = [int(v) for v in facings.values()]
    return int(sum(vals) / max(1, len(vals)))


def _enemy_counterattack(combat: Dict) -> List[Dict]:
    events: List[Dict] = []
    if not combat.get("active"):
        return events

    base_damage = 12
    if combat.get("jam_active"):
        base_damage -= 4
    if combat.get("decoy_deployed"):
        base_damage -= 3
    if combat.get("evasive"):
        base_damage -= 2
    if combat.get("fleet_split"):
        base_damage -= 1

    base_damage = max(3, base_damage)

    facing = "front"
    if combat.get("range_band") == "close":
        facing = "front"
    elif combat.get("range_band") == "medium":
        facing = "port"
    else:
        facing = "starboard"

    current = int(combat["shield_facings"].get(facing, 100))
    combat["shield_facings"][facing] = max(0, current - base_damage)

    events.append({
        "speaker": "Sol",
        "line": f"Incoming fire on the {facing} shield facing. That arc is now holding at {combat['shield_facings'][facing]} percent."
    })
    return events


def _fire_on_enemy(combat: Dict) -> List[Dict]:
    events: List[Dict] = []
    if not combat.get("weapons_hot"):
        events.append({"speaker": "Captain O'Connell", "line": "Weapons are not yet hot, Admiral."})
        return events

    if not combat.get("active"):
        events.append({"speaker": "Captain O'Connell", "line": "We have no active hostile target."})
        return events

    shield_damage = 22
    if combat.get("range_band") == "close":
        shield_damage += 8
    elif combat.get("range_band") == "medium":
        shield_damage += 3

    subsystem = combat.get("target_subsystem", "")
    if subsystem:
        shield_damage -= 4

    if combat["enemy_shields"] > 0:
        combat["enemy_shields"] = max(0, combat["enemy_shields"] - shield_damage)
        events.append({
            "speaker": "Sol",
            "line": f"Direct hit on {combat['enemy_name']}. Enemy shields now at {combat['enemy_shields']} percent."
        })
    else:
        hull_damage = 18 if not subsystem else 12
        combat["enemy_hull"] = max(0, combat["enemy_hull"] - hull_damage)
        if subsystem:
            events.append({
                "speaker": "Commander T'Vel",
                "line": f"Targeted strike confirmed. The enemy {subsystem} has taken measurable damage."
            })
        events.append({
            "speaker": "Sol",
            "line": f"Hull impact registered on {combat['enemy_name']}. Enemy hull integrity now {combat['enemy_hull']} percent."
        })

    if combat["enemy_hull"] <= 0:
        combat["active"] = False
        events.append({"speaker": "Captain O'Connell", "line": "Target disabled. The tactical picture is ours again."})

    return events


def process_combat_orders(world_state: Dict, user_input: str) -> List[Dict]:
    ensure_combat_state(world_state)
    lowered = user_input.lower()
    combat = world_state["combat_state"]
    events: List[Dict] = []

    if not combat["active"]:
        return events

    acted = False

    if "raise shields" in lowered or "shields up" in lowered:
        for facing in combat["shield_facings"]:
            combat["shield_facings"][facing] = min(100, int(combat["shield_facings"][facing]) + 5)
        events.append({
            "speaker": "Captain O'Connell",
            "line": f"All shield facings reinforced. Average shield strength now {_average_shields(combat)} percent."
        })
        acted = True

    if "arm weapons" in lowered or "weapons hot" in lowered:
        combat["weapons_hot"] = True
        events.append({"speaker": "Captain O'Connell", "line": "Weapons are hot, Admiral."})
        acted = True

    if "evasive" in lowered:
        combat["evasive"] = True
        events.append({"speaker": "Captain O'Connell", "line": "Executing evasive pattern now."})
        acted = True

    if "close range" in lowered or "move closer" in lowered or "take us closer" in lowered:
        combat["range_band"] = "medium" if combat["range_band"] == "long" else "close"
        events.append({"speaker": "Captain O'Connell", "line": f"We are now at {combat['range_band']} range."})
        acted = True

    if "pull back" in lowered or "increase range" in lowered or "back us off" in lowered:
        combat["range_band"] = "medium" if combat["range_band"] == "close" else "long"
        events.append({"speaker": "Captain O'Connell", "line": f"Increasing separation. We are now at {combat['range_band']} range."})
        acted = True

    if "rotate shields" in lowered:
        sf = combat["shield_facings"]
        sf["front"], sf["rear"], sf["port"], sf["starboard"] = sf["rear"], sf["port"], sf["starboard"], sf["front"]
        events.append({"speaker": "Sol", "line": "Shield geometry rotated. The strongest remaining arc is now forward."})
        acted = True

    if "jam" in lowered:
        combat["jam_active"] = True
        events.append({"speaker": "Sol", "line": "Jamming field engaged. Enemy targeting solution should be less stable now."})
        acted = True

    if "decoy" in lowered:
        combat["decoy_deployed"] = True
        events.append({"speaker": "Captain O'Connell", "line": "Decoy package deployed. Let's see if they bite."})
        acted = True

    if "tractor" in lowered:
        combat["tractor_lock"] = True
        events.append({"speaker": "Sol", "line": f"Attempting tractor lock on {combat['enemy_name']} now."})
        acted = True

    if "split the fleet" in lowered or "split fleet" in lowered:
        combat["fleet_split"] = True
        events.append({"speaker": "Captain O'Connell", "line": "Splitting the formation to widen the tactical picture."})
        acted = True

    if "target engines" in lowered:
        combat["target_subsystem"] = "engines"
        events.append({"speaker": "Commander T'Vel", "line": "Targeting solution adjusted for enemy propulsion."})
        acted = True
    elif "target weapons" in lowered:
        combat["target_subsystem"] = "weapons"
        events.append({"speaker": "Commander T'Vel", "line": "Targeting solution adjusted for enemy weapons."})
        acted = True
    elif "target shields" in lowered:
        combat["target_subsystem"] = "shield emitters"
        events.append({"speaker": "Commander T'Vel", "line": "Targeting solution adjusted for enemy shield emitters."})
        acted = True

    if "fire" in lowered or "attack" in lowered or "phasers" in lowered or "torpedo" in lowered:
        events.extend(_fire_on_enemy(combat))
        acted = True

    if acted and combat.get("active"):
        events.extend(_enemy_counterattack(combat))

    if combat.get("enemy_hull", 100) <= 0:
        combat["active"] = False
        world_state.setdefault("threat_contacts", []).clear()
        world_state.setdefault("command", {})["alert_status"] = "yellow"

    return events