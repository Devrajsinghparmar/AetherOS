import streamlit as st
from pathlib import Path
from langchain_core.messages import AIMessageChunk
from agents import build_chat_agent, AVAILABLE_MODELS
import approvals
from research_panel import render_research_panel

from cli_engin import VirtualLinuxFS, DRIVE_ROOT

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="AetherOS | Prismatic AI IDE & Linux CLI",
    page_icon="💠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- NEBULA GLASS, SEAMLESS CHAT & 100% VS CODE EXPLORER CSS ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }
    code, pre, textarea, .mono {
        font-family: 'JetBrains Mono', monospace !important;
    }

    /* 1. ANIMATED PRISMATIC NEBULA BACKGROUND */
    .stApp {
        background-color: #03050C;
        background-image:
            radial-gradient(circle at 12% 18%, rgba(56, 189, 248, 0.16) 0%, transparent 42%),
            radial-gradient(circle at 88% 12%, rgba(192, 132, 252, 0.16) 0%, transparent 44%),
            radial-gradient(circle at 50% 92%, rgba(45, 212, 191, 0.12) 0%, transparent 48%);
        background-size: 160% 160%;
        animation: nebulaDrift 18s ease-in-out infinite alternate;
        color: #F8FAFC;
    }

    .stApp::before {
        content: "";
        position: fixed;
        inset: 0;
        background-image: radial-gradient(rgba(148, 163, 184, 0.13) 1px, transparent 1px);
        background-size: 28px 28px;
        pointer-events: none;
        z-index: 0;
    }

    @keyframes nebulaDrift {
        0%   { background-position: 0% 25%; }
        50%  { background-position: 100% 55%; }
        100% { background-position: 25% 100%; }
    }

    @keyframes shineSweep {
        0%   { transform: translateX(-120%) skewX(-20deg); }
        100% { transform: translateX(260%) skewX(-20deg); }
    }

    .block-container {
        position: relative;
        z-index: 1;
        padding-top: 1.3rem !important;
        padding-bottom: 5.5rem !important;
        max-width: 1460px;
    }

    #MainMenu, footer { visibility: hidden; }
    header { background: transparent !important; }

    /* 2. 100% VS CODE EXPLORER SIDEBAR */
    section[data-testid="stSidebar"] {
        background: rgba(7, 10, 19, 0.94) !important;
        backdrop-filter: blur(22px);
        border-right: 1px solid rgba(56, 189, 248, 0.14) !important;
    }
    section[data-testid="stSidebar"] > div:first-child {
        padding-top: 0.85rem !important;
        padding-left: 0.65rem !important;
        padding-right: 0.65rem !important;
    }

    /* VS Code Section Header (EXPLORER / DRIVE) */
    .vscode-header {
        font-size: 0.69rem;
        font-weight: 700;
        letter-spacing: 0.09em;
        text-transform: uppercase;
        color: #94A3B8;
        padding: 0.35rem 0.4rem 0.25rem 0.4rem;
        display: flex;
        align-items: center;
        justify-content: space-between;
        user-select: none;
    }
    .vscode-section-bar {
        background: rgba(255, 255, 255, 0.03);
        border-top: 1px solid rgba(255, 255, 255, 0.06);
        border-bottom: 1px solid rgba(255, 255, 255, 0.06);
        font-size: 0.70rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: #CBD5E1;
        padding: 0.28rem 0.5rem;
        margin: 0.45rem -0.65rem 0.35rem -0.65rem;
    }

    /* VS Code Folder Expander Rows */
    section[data-testid="stSidebar"] details {
        border: none !important;
        background: transparent !important;
        margin-bottom: 1px !important;
    }
    section[data-testid="stSidebar"] summary {
        padding: 0.22rem 0.35rem !important;
        border-radius: 4px !important;
        font-size: 0.82rem !important;
        font-weight: 500 !important;
        color: #CCCCCC !important;
        line-height: 1.35 !important;
        transition: background 0.12s ease;
    }
    section[data-testid="stSidebar"] summary:hover {
        background: rgba(255, 255, 255, 0.06) !important;
        color: #FFFFFF !important;
    }
    /* Indent Guide Line Inside Expanded VS Code Folders */
    section[data-testid="stSidebar"] details > div {
        border-left: 1px solid rgba(148, 163, 184, 0.20) !important;
        margin-left: 0.62rem !important;
        padding-left: 0.42rem !important;
        padding-top: 1px !important;
        padding-bottom: 2px !important;
    }

    /* VS Code Tree Item Rows (Files) */
    section[data-testid="stSidebar"] .stButton > button {
        background: transparent !important;
        border: none !important;
        color: #CCCCCC !important;
        text-align: left !important;
        justify-content: flex-start !important;
        padding: 0.20rem 0.45rem !important;
        min-height: 1.65rem !important;
        height: 1.65rem !important;
        font-size: 0.81rem !important;
        font-weight: 400 !important;
        border-radius: 4px !important;
        margin: 0 !important;
        box-shadow: none !important;
        transition: background 0.12s ease, color 0.12s ease;
    }
    section[data-testid="stSidebar"] .stButton > button:hover {
        background: rgba(56, 189, 248, 0.12) !important;
        color: #FFFFFF !important;
    }

    /* 3. REMOVE USER & ASSISTANT AVATARS + MATCH CHAT TO BACKGROUND */
    [data-testid="stChatMessageAvatarUser"],
    [data-testid="stChatMessageAvatarAssistant"],
    [data-testid="stChatMessageAvatarCustom"] {
        display: none !important;
    }

    div[data-testid="stChatMessage"] {
        background: rgba(13, 19, 36, 0.42) !important;
        border: 1px solid rgba(148, 163, 184, 0.11) !important;
        border-radius: 12px !important;
        padding: 0.85rem 1.1rem !important;
        backdrop-filter: blur(12px);
        box-shadow: none !important;
        margin-bottom: 0.65rem !important;
        gap: 0 !important;
    }

    /* 4. MATCH BOTTOM SEARCH / CHAT INPUT BAR TO BACKGROUND */
    [data-testid="stBottom"],
    [data-testid="stBottom"] > div,
    [data-testid="stBottomBlockContainer"] {
        background: transparent !important;
        background-color: transparent !important;
    }

    [data-testid="stChatInput"] {
        background: rgba(9, 14, 28, 0.68) !important;
        backdrop-filter: blur(20px) !important;
        border: 1px solid rgba(56, 189, 248, 0.28) !important;
        border-radius: 14px !important;
        box-shadow: 0 8px 30px rgba(0, 0, 0, 0.45) !important;
    }
    [data-testid="stChatInput"]:focus-within {
        border-color: rgba(168, 85, 247, 0.65) !important;
        box-shadow: 0 0 20px rgba(56, 189, 248, 0.22) !important;
    }
    [data-testid="stChatInput"] textarea,
    [data-testid="stChatInput"] input {
        background: transparent !important;
        color: #F8FAFC !important;
    }
    [data-testid="stChatInput"] textarea::placeholder {
        color: #94A3B8 !important;
    }

    /* Prismatic Shine HUD Banner */
    .prism-hud {
        position: relative;
        overflow: hidden;
        background: linear-gradient(135deg, rgba(15, 23, 42, 0.72) 0%, rgba(9, 14, 28, 0.82) 100%);
        border: 1px solid rgba(125, 211, 252, 0.25);
        border-radius: 14px;
        padding: 0.8rem 1.2rem;
        margin-bottom: 0.85rem;
        display: flex;
        flex-wrap: wrap;
        gap: 0.75rem;
        justify-content: space-between;
        align-items: center;
        backdrop-filter: blur(14px);
    }
    .prism-hud::after {
        content: "";
        position: absolute;
        top: 0; left: 0;
        width: 35%; height: 100%;
        background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.06), transparent);
        animation: shineSweep 6s ease-in-out infinite;
        pointer-events: none;
    }

    .hud-left {
        display: flex;
        align-items: center;
        gap: 10px;
        font-size: 0.92rem;
    }
    .status-dot {
        width: 9px; height: 9px;
        border-radius: 50%;
        background: #34D399;
        box-shadow: 0 0 10px #34D399;
        display: inline-block;
    }
    .prompt-user { color: #34D399; font-weight: 700; }
    .prompt-path { color: #38BDF8; font-weight: 700; }

    .hud-badge {
        background: rgba(251, 191, 36, 0.10);
        border: 1px solid rgba(251, 191, 36, 0.30);
        color: #FCD34D;
        padding: 0.22rem 0.72rem;
        border-radius: 999px;
        font-size: 0.79rem;
        font-weight: 600;
    }

    /* Responsive Telemetry Strip */
    .telemetry-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 10px;
        margin-bottom: 0.9rem;
    }
    .tele-card {
        background: rgba(13, 19, 36, 0.48);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 0.6rem 0.85rem;
        backdrop-filter: blur(12px);
    }
    .tele-label {
        font-size: 0.67rem;
        text-transform: uppercase;
        letter-spacing: 0.07em;
        color: #94A3B8;
        font-weight: 600;
    }
    .tele-value {
        font-size: 0.95rem;
        font-weight: 700;
        color: #F1F5F9;
        margin-top: 2px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }

    /* Right-Pane Glass Editor */
    .editor-surface {
        background: rgba(10, 15, 28, 0.72);
        border: 1px solid rgba(168, 85, 247, 0.25);
        border-radius: 14px;
        padding: 1.1rem 1.25rem;
        backdrop-filter: blur(16px);
        max-height: 540px;
        overflow-y: auto;
    }

    /* Quick Command Pill Buttons */
    div[data-testid="column"] .stButton > button {
        background: rgba(15, 23, 42, 0.55);
        border: 1px solid rgba(56, 189, 248, 0.20);
        color: #E2E8F0;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        padding: 0.28rem 0.75rem;
        transition: all 0.2s ease;
    }
    div[data-testid="column"] .stButton > button:hover {
        background: linear-gradient(135deg, rgba(37, 99, 235, 0.42), rgba(124, 58, 237, 0.42));
        border-color: #38BDF8;
        color: #FFFFFF;
    }

    /* Mobile & Tablet Responsiveness */
    @media (max-width: 900px) {
        .telemetry-grid { grid-template-columns: repeat(2, 1fr); }
        .prism-hud { flex-direction: column; align-items: flex-start; }
    }
    @media (max-width: 520px) {
        .telemetry-grid { grid-template-columns: 1fr; }
    }
</style>
""", unsafe_allow_html=True)

# --- SESSION STATE INITIALIZATION ---
if "fs" not in st.session_state:
    st.session_state.fs = VirtualLinuxFS()
if "selected_model" not in st.session_state:
    st.session_state.selected_model = AVAILABLE_MODELS[0]
if "chat_agent" not in st.session_state:
    st.session_state.chat_agent = build_chat_agent(st.session_state.selected_model)
if "active_cwd_str" not in st.session_state:
    st.session_state.active_cwd_str = str(st.session_state.fs.cwd)
if "messages" not in st.session_state:
    st.session_state.messages = st.session_state.fs.load_folder_history()
if "last_dropped_sig" not in st.session_state:
    st.session_state.last_dropped_sig = ""
if "show_editor" not in st.session_state:
    st.session_state.show_editor = True

fs: VirtualLinuxFS = st.session_state.fs

# Auto-sync folder chat history whenever cwd changes
if str(fs.cwd) != st.session_state.active_cwd_str:
    st.session_state.active_cwd_str = str(fs.cwd)
    st.session_state.messages = fs.load_folder_history()


def run_cli_action(cmd_str: str):
    """Executes a CLI command from a quick-action button and updates persistent state."""
    is_cmd, cli_output, should_clear = fs.execute(cmd_str, st.session_state.messages)
    if is_cmd:
        if should_clear:
            st.session_state.messages = [
                {"role": "assistant", "content": cli_output, "is_cli": True}
            ]
        else:
            st.session_state.messages.append({"role": "user", "content": f"`$ {cmd_str}`", "is_cli": True})
            if cli_output:
                st.session_state.messages.append({"role": "assistant", "content": cli_output, "is_cli": True})
        fs.save_folder_history(st.session_state.messages)
        st.rerun()


def get_file_icon(filename: str, is_active: bool) -> str:
    """Returns VS Code-style language/file icons based on extension."""
    if is_active:
        return "💠"
    ext = Path(filename).suffix.lower()
    icon_map = {
        ".py": "🐍",
        ".md": "📘",
        ".json": "📋",
        ".js": "🟨",
        ".ts": "🔷",
        ".html": "🌐",
        ".css": "🎨",
        ".txt": "📝",
        ".csv": "📊",
    }
    return icon_map.get(ext, "📄")


def render_vscode_tree(directory: Path):
    """Renders a 100% VS Code-style collapsible folder & file tree."""
    entries = [
        p for p in sorted(directory.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        if not p.name.startswith(".")
    ]
    for entry in entries:
        rel_key = entry.relative_to(DRIVE_ROOT).as_posix()
        if entry.is_dir():
            is_current = (entry == fs.cwd)
            folder_label = f"📁 {entry.name}{'  ●' if is_current else ''}"
            with st.expander(folder_label, expanded=is_current):
                render_vscode_tree(entry)
        else:
            is_active = (entry == fs.active_file)
            icon = get_file_icon(entry.name, is_active)
            label = f"{icon} {entry.name}" + ("  •" if is_active else "")
            if st.button(label, key=f"file_{rel_key}", use_container_width=True):
                fs.cwd = entry.parent
                fs.active_file = entry
                st.session_state.show_editor = True
                st.rerun()


# --- SIDEBAR: 100% VS CODE EXPLORER ---
with st.sidebar:
    panel = st.radio("Panel", ["💻 Workspace", "🔬 Research"], horizontal=True, key="panel")
    st.markdown('<div class="vscode-header"><span>EXPLORER</span><span>•••</span></div>', unsafe_allow_html=True)

    # Collapsible DRIVE Tree Section
    st.markdown('<div class="vscode-section-bar">⌄ AETHER-DRIVE</div>', unsafe_allow_html=True)

    if any(not p.name.startswith(".") for p in DRIVE_ROOT.iterdir()):
        render_vscode_tree(DRIVE_ROOT)
    else:
        st.caption("No folders yet. Run `mkdir tech` or click `+` below.")

    # Collapsible Drag & Drop Import Section
    st.markdown('<div class="vscode-section-bar">⌄ IMPORT TO ACTIVE FOLDER</div>', unsafe_allow_html=True)
    dropped_files = st.file_uploader(
        "Drop files here",
        accept_multiple_files=True,
        key="sidebar_dropzone",
        label_visibility="collapsed",
        help="Drag and drop files directly into your current folder."
    )
    if dropped_files:
        sig = "|".join(f"{f.name}:{f.size}" for f in dropped_files)
        if sig != st.session_state.last_dropped_sig:
            imported = fs.import_uploaded_files(dropped_files)
            st.session_state.last_dropped_sig = sig
            st.session_state.messages.append({
                "role": "assistant",
                "content": f"📥 Imported into `{fs.get_prompt_path()}`: " + ", ".join(f"`{n}`" for n in imported),
                "is_cli": True
            })
            fs.save_folder_history(st.session_state.messages)
            st.rerun()

    # Collapsible Inference & Workspace Controls Section
    st.markdown('<div class="vscode-section-bar">⌄ RUNTIME & WORKSPACE</div>', unsafe_allow_html=True)
    chosen_model = st.selectbox(
        "Active Groq Model",
        AVAILABLE_MODELS,
        index=AVAILABLE_MODELS.index(st.session_state.selected_model),
        label_visibility="collapsed"
    )
    if chosen_model != st.session_state.selected_model:
        st.session_state.selected_model = chosen_model
        st.session_state.chat_agent = build_chat_agent(chosen_model)
        st.toast(f"Switched model to {chosen_model}")

    st.download_button(
        label=f"📦 Export `{fs.cwd.name}` (.zip)",
        data=fs.zip_current_folder(),
        file_name=f"{fs.cwd.name}_workspace.zip",
        mime="application/zip",
        use_container_width=True,
    )
    st.session_state.show_editor = st.toggle(
        "Split-Pane Editor",
        value=st.session_state.show_editor
    )

# --- RESEARCH PANEL ---
if panel == "🔬 Research":
    render_research_panel(fs)
    st.stop()

# --- COMPUTE LIVE WORKSPACE METRICS ---
all_visible = [p for p in DRIVE_ROOT.rglob("*") if not p.name.startswith(".")]
folder_count = sum(1 for p in all_visible if p.is_dir())
file_count = sum(1 for p in all_visible if p.is_file())
active_file_name = fs.active_file.name if (fs.active_file and fs.active_file.exists()) else "none"
active_file_kb = f"{round(fs.active_file.stat().st_size / 1024, 1)} KB" if (fs.active_file and fs.active_file.exists()) else "0.0 KB"
short_model_name = st.session_state.selected_model.split("/")[-1]

# --- TOP PRISMATIC TERMINAL HUD ---
st.markdown(f"""
<div class="prism-hud">
    <div class="hud-left mono">
        <span class="status-dot"></span>
        <span class="prompt-user">devraj@aether</span>:<span class="prompt-path">{fs.get_prompt_path()}</span>$
    </div>
    <div class="hud-badge mono">
        ✏️ Active File: {active_file_name}
    </div>
</div>

<div class="telemetry-grid">
    <div class="tele-card">
        <div class="tele-label">Workspace Folders</div>
        <div class="tele-value">📁 {folder_count} Directories</div>
    </div>
    <div class="tele-card">
        <div class="tele-label">Stored Documents</div>
        <div class="tele-value">📄 {file_count} Files</div>
    </div>
    <div class="tele-card">
        <div class="tele-label">Active File Size</div>
        <div class="tele-value">💾 {active_file_kb}</div>
    </div>
    <div class="tele-card">
        <div class="tele-label">Active LLM Node</div>
        <div class="tele-value">⚡ {short_model_name}</div>
    </div>
</div>
""", unsafe_allow_html=True)

# --- QUICK CLI ACTION BAR ---
q1, q2, q3, q4, q5 = st.columns(5)
if q1.button("📂 ls", use_container_width=True):
    run_cli_action("ls")
if q2.button("🌲 tree", use_container_width=True):
    run_cli_action("tree")
if q3.button("💾 save", use_container_width=True):
    run_cli_action("save")
if q4.button("📖 help", use_container_width=True):
    run_cli_action("help")
if q5.button("🧹 clear", use_container_width=True):
    run_cli_action("clear")

st.markdown("<div style='height: 0.4rem;'></div>", unsafe_allow_html=True)

# --- RESPONSIVE SPLIT WORKSPACE ---
has_open_file = st.session_state.show_editor and fs.active_file and fs.active_file.exists()
if has_open_file:
    chat_col, editor_col = st.columns([1.35, 1], gap="large")
else:
    chat_col = st.container()
    editor_col = None

with chat_col:
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

if editor_col is not None:
    with editor_col:
        h_left, h_right = st.columns([4, 1])
        h_left.markdown(f"#### 💠 `{fs.active_file.name}`")
        if h_right.button("✕", key="close_editor_btn", help="Close Editor Pane", use_container_width=True):
            st.session_state.show_editor = False
            st.rerun()

        file_text = fs.active_file.read_text(encoding="utf-8", errors="ignore")
        word_count = len(file_text.split())
        st.caption(f"Path: `{fs.get_prompt_path()}/{fs.active_file.name}` • {word_count} words • {len(file_text)} chars")

        tab_preview, tab_edit = st.tabs(["👁️ Rendered Preview", "✏️ Code / Markdown Editor"])

        with tab_preview:
            st.markdown('<div class="editor-surface">', unsafe_allow_html=True)
            st.markdown(
                file_text if file_text.strip()
                else "*(Empty file — ask the AI to write content here or switch to the Editor tab.)*"
            )
            st.markdown('</div>', unsafe_allow_html=True)

        with tab_edit:
            updated_text = st.text_area(
                "Edit File",
                value=file_text,
                height=360,
                label_visibility="collapsed"
            )
            b_save, b_dl = st.columns(2)
            if b_save.button("💾 Save Changes", use_container_width=True):
                fs.active_file.write_text(updated_text, encoding="utf-8")
                st.toast(f"Saved {fs.active_file.name}")
                st.rerun()
            b_dl.download_button(
                label="⬇️ Download File",
                data=updated_text,
                file_name=fs.active_file.name,
                mime="text/plain",
                use_container_width=True
            )


def render_pending_changes():
    """Shows AI-proposed edits with a diff and Approve / Reject buttons."""
    if "approval_notice" in st.session_state:
        st.info(st.session_state.pop("approval_notice"))
    for item in approvals.list_pending():
        with st.container(border=True):
            st.markdown(f"**📝 AI wants to change** `~/{item['path']}`")
            st.code(approvals.make_diff(item) or "(no text changes)", language="diff")
            yes, no = st.columns(2)
            if yes.button("✅ Approve", key=f"ok_{item['id']}", use_container_width=True):
                st.session_state.approval_notice = approvals.approve(item["id"])
                st.rerun()
            if no.button("❌ Reject", key=f"no_{item['id']}", use_container_width=True):
                approvals.reject(item["id"])
                st.session_state.approval_notice = f"Rejected change to {item['path']}"
                st.rerun()


with chat_col:
    render_pending_changes()


def stream_agent_reply(history_with_context):
    for chunk, _ in st.session_state.chat_agent.stream(
        {"messages": history_with_context},
        stream_mode="messages",
    ):
        if isinstance(chunk, AIMessageChunk) and chunk.content and not chunk.tool_call_chunks:
            yield chunk.content


# --- UNIFIED CLI, '+' FILE/FOLDER IMPORT & AI CHAT BAR ---
submission = st.chat_input(
    f"{fs.get_prompt_path()}$ Command, AI prompt, or '+' to import files/folders...",
    accept_file="directory",
)

if submission:
    user_text = submission.text.strip() if submission.text else ""
    attached_files = submission.files if getattr(submission, "files", None) else []

    imported_summary = ""
    if attached_files:
        imported_paths = fs.import_uploaded_files(attached_files)
        st.session_state.messages.append({
            "role": "assistant",
            "content": f"📎 Imported **{len(imported_paths)}** item(s) into `{fs.get_prompt_path()}`: " + ", ".join(f"`{p}`" for p in imported_paths),
            "is_cli": True
        })
        fs.save_folder_history(st.session_state.messages)

        snippets = []
        for uf in attached_files[:5]:
            try:
                raw_txt = uf.getvalue().decode("utf-8", errors="ignore")[:2500]
                snippets.append(f"--- File: {uf.name} ---\n{raw_txt}")
            except Exception:
                pass
        if snippets:
            imported_summary = "\n\nAttached File Contents:\n" + "\n\n".join(snippets)

        if not user_text:
            st.rerun()

    if user_text:
        is_cmd, cli_output, should_clear = fs.execute(user_text, st.session_state.messages)

        if is_cmd:
            if should_clear:
                st.session_state.messages = [
                    {"role": "assistant", "content": cli_output, "is_cli": True}
                ]
            else:
                st.session_state.messages.append({"role": "user", "content": f"`$ {user_text}`", "is_cli": True})
                if cli_output:
                    st.session_state.messages.append({"role": "assistant", "content": cli_output, "is_cli": True})
            fs.save_folder_history(st.session_state.messages)
            st.rerun()

        st.session_state.messages.append({"role": "user", "content": user_text, "is_cli": False})
        with chat_col:
            with st.chat_message("user"):
                st.markdown(user_text)

        # Refresh active file name after any imports
        current_active_name = fs.active_file.name if fs.active_file else "none"
        rel_dir = fs.get_prompt_path().lstrip("~/")
        workspace_context = (
            f"[Workspace Context: User is inside '{fs.get_prompt_path()}', active file is '{current_active_name}'. "
            f"When creating or writing files via drive_write_file, default relative paths under '{rel_dir}' "
            f"unless the user specifies another folder.]{imported_summary}"
        )
        recent_chat = [
            (m["role"], m["content"])
            for m in st.session_state.messages[-4:]
            if not m.get("is_cli")
        ]
        messages_payload = [("system", workspace_context)] + recent_chat

        with chat_col:
            with st.chat_message("assistant"):
                reply = st.write_stream(stream_agent_reply(messages_payload))

        st.session_state.messages.append({"role": "assistant", "content": reply, "is_cli": False})
        fs.save_folder_history(st.session_state.messages)
        st.rerun()