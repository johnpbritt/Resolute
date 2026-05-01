import math
import streamlit as st
from save_system import ensure_directories, ensure_world_state_exists, load_world_state, save_world_state, create_backup, append_captains_log, get_latest_backup_file
from story_engine import get_current_briefing, process_player_input, import_campaign_notes
from import_tool import parse_notes_to_entries
from episode_manager import start_new_episode, get_episode_summary
from snapshot_engine import ensure_snapshot_state, list_command_snapshots
from decision_matrix import ensure_decision_state, get_active_decision_matrix

st.set_page_config(page_title="USS Resolute", page_icon="🖖", layout="wide")

ALERT_STYLES = {"green": {"accent": "#5be37a", "band": "rgba(91,227,122,0.35)", "label": "Green Alert"}, "yellow": {"accent": "#ffd166", "band": "rgba(255,209,102,0.45)", "label": "Yellow Alert"}, "red": {"accent": "#ff6b6b", "band": "rgba(255,107,107,0.50)", "label": "Red Alert"}, "blue": {"accent": "#7cc6fe", "band": "rgba(124,198,254,0.45)", "label": "Blue Alert"}}
MODE_UI = {"bridge": {"title": "Bridge Tactical Channel", "subtitle": "Real-time command and response.", "placeholder": "Issue a concise bridge order or request a tactical update.", "button": "Transmit Order", "telemetry_default": True}, "narrative": {"title": "Narrative View", "subtitle": "Live scene continuity and character-driven flow.", "placeholder": "Open a scene, ask a character something personal, or move the story forward.", "button": "Continue Scene", "telemetry_default": False}, "diplomatic": {"title": "Diplomatic Channel", "subtitle": "Formal exchanges, negotiation, and command nuance.", "placeholder": "Open negotiations, request terms, or address Starfleet or an outside party.", "button": "Open Channel", "telemetry_default": False}}

def ensure_ui_defaults(world_state: dict) -> dict:
    ui = world_state.setdefault("ui_state", {})
    ui.setdefault("last_scene_output", "")
    ui.setdefault("last_processed_input", "")
    ui.setdefault("last_error", "")
    ui.setdefault("conversation_mode", "narrative")
    ui.setdefault("selected_ship", "USS Resolute")
    world_state.setdefault("command", {}).setdefault("alert_status", "green")
    world_state.setdefault("task_force", [])
    world_state.setdefault("task_force_status", {})
    for ship in world_state.get("task_force", []):
        name = ship.get("name")
        if name and name not in world_state["task_force_status"]:
            world_state["task_force_status"][name] = "with_flagship"
    world_state.setdefault("sensor_contacts", [])
    world_state.setdefault("threat_contacts", [])
    world_state.setdefault("active_mission_intel", {})
    world_state.setdefault("combat_state", {})
    world_state.setdefault("pending_tasks", [])
    ensure_snapshot_state(world_state)
    ensure_decision_state(world_state)
    return world_state

def get_display_text(world_state: dict) -> str:
    last_scene = world_state.get("ui_state", {}).get("last_scene_output", "").strip()
    return last_scene if last_scene else get_current_briefing(world_state)

def inject_styles(alert_status: str) -> None:
    alert = ALERT_STYLES.get(alert_status, ALERT_STYLES["green"])
    st.markdown(f"""<style>
html, body, [data-testid="stAppViewContainer"] {{ background: radial-gradient(circle at top left, #101a29 0%, #090d14 40%, #070b11 100%); color: #e6eef8; }}
[data-testid="stHeader"] {{ background: rgba(0,0,0,0); }}
.bridge-shell {{ background: linear-gradient(180deg, rgba(17,23,34,0.96), rgba(11,17,25,0.96)); border:1px solid rgba(255,255,255,0.07); border-radius:22px; padding:1rem 1.1rem; box-shadow:0 16px 40px rgba(0,0,0,0.32), 0 0 0 2px {alert['band']} inset; }}
.alert-band {{ height:10px; border-radius:999px; background: linear-gradient(90deg, transparent 0%, {alert['accent']} 25%, {alert['accent']} 75%, transparent 100%); opacity:0.9; margin-bottom:12px; }}
.bridge-header {{ display:flex; gap:12px; margin-bottom:14px; }}
.bridge-pill {{ flex:1; background: linear-gradient(90deg, rgba(242,143,59,0.18), rgba(255,176,87,0.10)); border-left:6px solid #f28f3b; border-radius:16px; padding:10px 14px; }}
.bridge-pill.alt {{ background: linear-gradient(90deg, rgba(103,208,255,0.16), rgba(103,208,255,0.08)); border-left:6px solid #67d0ff; }}
.bridge-pill.alert {{ border-left:6px solid {alert['accent']}; }}
.bridge-label {{ font-size:0.74rem; text-transform:uppercase; letter-spacing:0.08em; color:#9db2c8; margin-bottom:3px; }}
.bridge-value {{ font-size:1rem; color:#e6eef8; font-weight:600; }}
.cinematic-panel, .computer-box, .mission-box, .tactical-frame {{ background: linear-gradient(180deg, rgba(19,27,38,0.92), rgba(12,18,26,0.92)); border:1px solid rgba(255,255,255,0.06); border-radius:18px; padding:16px; margin-bottom:14px; }}
.cinematic-panel {{ border-left:6px solid {alert['accent']}; }}
.section-title {{ font-size:0.82rem; color:#9db2c8; text-transform:uppercase; letter-spacing:0.08em; margin-bottom:10px; }}
.dialogue-card {{ background: rgba(255,255,255,0.025); border:1px solid rgba(255,255,255,0.05); border-radius:16px; padding:12px 14px; margin-bottom:10px; }}
.speaker {{ color:#ffb057; font-weight:700; margin-bottom:4px; }}
.speaker.sol {{ color:#67d0ff; }} .speaker.tvel {{ color:#c8a9ff; }} .speaker.tlan {{ color:#ff8585; }} .speaker.computer {{ color:#a7d8ff; }}
.badge {{ display:inline-block; padding:4px 10px; border-radius:999px; font-size:0.75rem; margin-right:6px; margin-bottom:6px; background: rgba(103,208,255,0.12); border:1px solid rgba(103,208,255,0.25); }}
[data-testid="stButton"] > button {{ border-radius:14px; border:1px solid rgba(255,255,255,0.06); background: linear-gradient(90deg, rgba(242,143,59,0.98), rgba(255,176,87,0.98)); color:#101318; font-weight:700; }}
[data-testid="stForm"] {{ background: linear-gradient(180deg, rgba(17,23,34,0.95), rgba(11,17,25,0.95)); border:1px solid rgba(255,255,255,0.06); border-radius:18px; padding:14px; }}
[data-testid="stTextArea"] textarea {{ background: rgba(255,255,255,0.12) !important; color:#0a1018 !important; border-radius:14px !important; font-weight:700 !important; caret-color:#0a1018 !important; }}
.small-muted {{ color:#9db2c8; font-size:0.88rem; }}
</style>""", unsafe_allow_html=True)

def parse_scene_output(text: str):
    if not text:
        return "", [], []
    scene_lines, dialogue, status_lines = [], [], []
    section = "scene"
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.lower().startswith("### scene"):
            section = "scene"; continue
        if line.lower().startswith("**status update**"):
            section = "status"; continue
        if line.startswith("**") and ":**" in line:
            speaker, remainder = line.split(":**", 1)
            dialogue.append((speaker.replace("**","").strip(), remainder.strip())); continue
        if section == "status" and line.startswith("- "):
            status_lines.append(line[2:].strip())
        else:
            scene_lines.append(line)
    return "\n".join(scene_lines), dialogue, status_lines

def speaker_class(speaker: str) -> str:
    s = speaker.lower()
    if "sol" in s: return "sol"
    if "t'vel" in s or "tvel" in s: return "tvel"
    if "t'lan" in s or "tlan" in s: return "tlan"
    if "computer" in s: return "computer"
    return ""

def render_bridge_header(world_state: dict) -> None:
    timeline = world_state.get("timeline", {}); command = world_state.get("command", {})
    current_mission = None
    for mission in reversed(world_state.get("missions", [])):
        if mission.get("status") in {"assigned", "active", "paused"}:
            current_mission = mission; break
    mission_display = current_mission.get("mission_code", "Open Operations") if current_mission else "Open Operations"
    alert_label = ALERT_STYLES.get(command.get("alert_status", "green"), ALERT_STYLES["green"])["label"]
    st.markdown('<div class="bridge-shell"><div class="alert-band"></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="bridge-header"><div class="bridge-pill alert"><div class="bridge-label">Alert Status</div><div class="bridge-value">{alert_label}</div></div><div class="bridge-pill"><div class="bridge-label">Stardate</div><div class="bridge-value">{timeline.get("current_stardate", "Unknown")}</div></div><div class="bridge-pill alt"><div class="bridge-label">Current Position</div><div class="bridge-value">{timeline.get("current_location", "USS Resolute")}</div></div><div class="bridge-pill"><div class="bridge-label">Command Authority</div><div class="bridge-value">{command.get("direct_superior", "Starfleet Command")}</div></div><div class="bridge-pill alt"><div class="bridge-label">Operational Focus</div><div class="bridge-value">{mission_display}</div></div></div><div class="cinematic-panel"><div class="section-title">Situation</div><div>{timeline.get("active_thread", "Awaiting developments.")}</div></div>', unsafe_allow_html=True)

def render_pending_tasks(world_state: dict) -> None:
    tasks = world_state.get("pending_tasks", [])
    st.markdown('<div class="mission-box"><div class="section-title">Pending Tasks</div>', unsafe_allow_html=True)
    if tasks:
        for task in tasks[-6:]:
            st.markdown(f"- {task.get('assigned_to', 'Unknown')}: {task.get('description', 'Pending task')}")
    else:
        st.markdown('<div class="small-muted">No unresolved operational tasks.</div>', unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

def render_snapshot_panel(world_state: dict) -> None:
    names = list_command_snapshots(world_state)
    st.markdown('<div class="mission-box"><div class="section-title">Command Snapshots</div>', unsafe_allow_html=True)
    if names:
        for name in reversed(names[-5:]):
            st.markdown(f"- {name}")
    else:
        st.markdown('<div class="small-muted">No snapshots yet.</div>', unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

def quick_prompt(prompt: str):
    try:
        output, updated_state, log_entry = process_player_input(st.session_state.world_state, prompt)
        updated_state = ensure_ui_defaults(updated_state)
        updated_state["ui_state"]["last_scene_output"] = output
        updated_state["ui_state"]["last_processed_input"] = prompt
        updated_state["ui_state"]["last_error"] = ""
        st.session_state.world_state = updated_state
        st.session_state.last_output = output
        st.session_state.last_error = ""
        save_world_state(updated_state); create_backup(updated_state); append_captains_log(log_entry)
        st.rerun()
    except Exception as exc:
        st.session_state.last_error = f"{type(exc).__name__}: {exc}"
        st.error(st.session_state.last_error)

ensure_directories(); ensure_world_state_exists()
if "world_state" not in st.session_state:
    st.session_state.world_state = ensure_ui_defaults(load_world_state())
if "last_output" not in st.session_state:
    st.session_state.last_output = get_display_text(st.session_state.world_state)
if "last_error" not in st.session_state:
    st.session_state.last_error = ""
st.session_state.world_state = ensure_ui_defaults(st.session_state.world_state)
mode = st.session_state.world_state.get("ui_state", {}).get("conversation_mode", "narrative")
alert_status = st.session_state.world_state.get("command", {}).get("alert_status", "green")
inject_styles(alert_status)
mode_cfg = MODE_UI.get(mode, MODE_UI["narrative"])

st.title("USS Resolute")
st.caption(mode_cfg["title"])

with st.sidebar:
    mode = st.selectbox("Conversation Mode", ["bridge", "narrative", "diplomatic"], index=["bridge", "narrative", "diplomatic"].index(st.session_state.world_state.get("ui_state", {}).get("conversation_mode", "narrative")))
    if mode != st.session_state.world_state.get("ui_state", {}).get("conversation_mode", "narrative"):
        st.session_state.world_state.setdefault("ui_state", {})["conversation_mode"] = mode
        save_world_state(st.session_state.world_state); st.rerun()

    if st.button("New Episode", use_container_width=True):
        st.session_state.world_state, summary = start_new_episode(st.session_state.world_state)
        st.session_state.world_state = ensure_ui_defaults(st.session_state.world_state)
        st.session_state.last_output = get_current_briefing(st.session_state.world_state)
        st.session_state.world_state["ui_state"]["last_scene_output"] = st.session_state.last_output
        save_world_state(st.session_state.world_state); create_backup(st.session_state.world_state); append_captains_log("Episode initialized.\n\n" + summary)
        st.rerun()

    if st.button("Save", use_container_width=True):
        save_world_state(st.session_state.world_state); create_backup(st.session_state.world_state)

    if st.button("Refresh Bridge Display", use_container_width=True):
        st.session_state.world_state = ensure_ui_defaults(load_world_state())
        st.session_state.last_output = get_display_text(st.session_state.world_state)
        st.rerun()

    if st.button("Continue Scene", use_container_width=True):
        quick_prompt("Continue")

    if st.button("Create Snapshot", use_container_width=True):
        quick_prompt("Computer, create command snapshot")
    if st.button("List Snapshots", use_container_width=True):
        quick_prompt("Computer, list command snapshots")
    if st.button("Restore Previous", use_container_width=True):
        quick_prompt("Computer, restore previous snapshot")

    latest_backup = get_latest_backup_file()
    st.markdown("**Archive Snapshot:**  \n" + (latest_backup.name if latest_backup else "No recent snapshot"))

render_bridge_header(st.session_state.world_state)

scene_text, dialogue_items, status_lines = parse_scene_output(st.session_state.last_output)
matrix = get_active_decision_matrix(st.session_state.world_state)

left, right = st.columns([1.7, 1.1], gap="large")
with left:
    st.markdown(f'<div class="small-muted" style="margin-bottom:10px;">{mode_cfg["subtitle"]}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="cinematic-panel"><div class="section-title">Current Scene</div><div>{scene_text if scene_text else "Awaiting command."}</div></div>', unsafe_allow_html=True)

    if matrix.get("active"):
        st.markdown('<div class="mission-box"><div class="section-title">Command Assessment</div>', unsafe_allow_html=True)
        st.markdown(matrix.get("dilemma", "A decision point has emerged."))
        for option in matrix.get("options", []):
            st.markdown(f"- **{option.get('key')}. {option.get('title')}** — {option.get('description')}")
            st.caption("Risk: " + option.get("risk", "Unknown"))
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            if st.button("Choose A", use_container_width=True): quick_prompt("A")
        with c2:
            if st.button("Choose B", use_container_width=True): quick_prompt("B")
        with c3:
            if st.button("Choose C", use_container_width=True): quick_prompt("C")
        with c4:
            if st.button("Choose D", use_container_width=True): quick_prompt("D")
        st.markdown("Respond with A, B, C, D, or type a hybrid plan.", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    render_pending_tasks(st.session_state.world_state)
    render_snapshot_panel(st.session_state.world_state)

    if dialogue_items:
        st.markdown('<div class="computer-box"><div class="section-title">Bridge Dialogue</div>', unsafe_allow_html=True)
        for speaker, line in dialogue_items:
            st.markdown(f'<div class="dialogue-card"><div class="speaker {speaker_class(speaker)}">{speaker}</div><div>{line}</div></div>', unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with st.form("bridge_command_form", clear_on_submit=True):
        command_text = st.text_area("Command Input", height=120, placeholder=mode_cfg["placeholder"], label_visibility="collapsed")
        submitted = st.form_submit_button(mode_cfg["button"])
    if submitted:
        if command_text.strip():
            quick_prompt(command_text.strip())
        else:
            st.warning("Enter a command first.")

    if status_lines:
        with st.expander("Bridge Telemetry", expanded=mode_cfg["telemetry_default"]):
            for line in status_lines:
                st.markdown(f"- {line}")

with right:
    st.markdown('<div class="mission-box"><div class="section-title">Diagnostics</div>', unsafe_allow_html=True)
    st.json({
        "mission": st.session_state.world_state.get("active_mission_intel", {}),
        "pending_tasks": st.session_state.world_state.get("pending_tasks", []),
        "decision_matrix": matrix,
        "interrupt_queue": st.session_state.world_state.get("interrupt_queue", []),
    })
    st.markdown("</div>", unsafe_allow_html=True)

st.markdown("### Episode Record")
st.markdown(get_episode_summary(st.session_state.world_state))
