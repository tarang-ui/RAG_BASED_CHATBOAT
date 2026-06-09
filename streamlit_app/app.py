"""
FileAI Assistant — Streamlit Frontend
A beautiful RAG-based document chatbot interface powered by the FastAPI backend.
"""

import os
import streamlit as st  # type: ignore[import-untyped]
import requests  # type: ignore[import-untyped]
import json
import time
from pathlib import Path

# ── Page Configuration ────────────────────────────────────────────────────────
st.set_page_config(
    page_title="FileAI Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "Get Help": "https://github.com/tarang-ui/RAG_BASED_CHATBOAT",
        "About": "FileAI Assistant — RAG-Based Document Chatbot",
    },
)

# ── Constants ─────────────────────────────────────────────────────────────────
API_BASE = os.environ.get("BACKEND_URL", "http://localhost:8000")
ALLOWED_EXTENSIONS = [".pdf", ".txt", ".docx", ".doc", ".csv", ".xlsx", ".xls", ".md"]
SAMPLE_QUESTIONS = [
    "📄 What is the main topic of this document?",
    "🔑 What are the key points covered?",
    "📊 Summarize the most important findings.",
    "❓ What conclusions does the document draw?",
    "📅 Are there any dates or deadlines mentioned?",
]

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* ── Global Reset & Base ── */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

html, body, [data-testid="stApp"] {
    font-family: 'Inter', sans-serif !important;
    background: #0a0d14 !important;
    color: #e2e8f0 !important;
}

/* ── Hide Streamlit chrome ── */
#MainMenu, footer, header { visibility: hidden !important; }
[data-testid="stToolbar"] { display: none !important; }
[data-testid="stDecoration"] { display: none !important; }

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f1420 0%, #111827 100%) !important;
    border-right: 1px solid rgba(99,102,241,0.2) !important;
}
[data-testid="stSidebar"] > div:first-child { padding-top: 0 !important; }

/* ── Main content area ── */
[data-testid="stMain"] {
    background: #0a0d14 !important;
}
.main .block-container {
    padding: 1.5rem 2rem !important;
    max-width: 900px !important;
}

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: #0f1420; }
::-webkit-scrollbar-thumb { background: rgba(99,102,241,0.5); border-radius: 3px; }

/* ── File uploader ── */
[data-testid="stFileUploader"] {
    background: rgba(99,102,241,0.05) !important;
    border: 2px dashed rgba(99,102,241,0.4) !important;
    border-radius: 12px !important;
    transition: all 0.2s ease !important;
}
[data-testid="stFileUploader"]:hover {
    border-color: rgba(99,102,241,0.8) !important;
    background: rgba(99,102,241,0.08) !important;
}
[data-testid="stFileUploader"] label { color: #a5b4fc !important; }

/* ── Buttons ── */
.stButton > button {
    background: linear-gradient(135deg, #6366f1, #8b5cf6) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 0.5rem 1.25rem !important;
    font-weight: 600 !important;
    font-size: 0.875rem !important;
    letter-spacing: 0.02em !important;
    transition: all 0.2s ease !important;
    box-shadow: 0 4px 15px rgba(99,102,241,0.3) !important;
}
.stButton > button:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 20px rgba(99,102,241,0.5) !important;
    background: linear-gradient(135deg, #7c3aed, #6366f1) !important;
}
.stButton > button:active { transform: translateY(0) !important; }

/* ── Delete button ── */
.delete-btn > button {
    background: rgba(239,68,68,0.15) !important;
    color: #f87171 !important;
    border: 1px solid rgba(239,68,68,0.3) !important;
    box-shadow: none !important;
    padding: 0.25rem 0.6rem !important;
    border-radius: 6px !important;
}
.delete-btn > button:hover {
    background: rgba(239,68,68,0.3) !important;
    transform: none !important;
    box-shadow: none !important;
}

/* ── Text input ── */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea {
    background: rgba(255,255,255,0.04) !important;
    border: 1px solid rgba(99,102,241,0.3) !important;
    border-radius: 12px !important;
    color: #e2e8f0 !important;
    padding: 0.75rem 1rem !important;
    font-family: 'Inter', sans-serif !important;
    transition: all 0.2s ease !important;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus {
    border-color: #6366f1 !important;
    box-shadow: 0 0 0 3px rgba(99,102,241,0.15) !important;
    outline: none !important;
    background: rgba(255,255,255,0.06) !important;
}

/* ── Checkbox ── */
[data-testid="stCheckbox"] label { color: #cbd5e1 !important; }

/* ── Select box ── */
[data-testid="stSelectbox"] > div > div {
    background: rgba(255,255,255,0.04) !important;
    border: 1px solid rgba(99,102,241,0.3) !important;
    border-radius: 10px !important;
    color: #e2e8f0 !important;
}

/* ── Progress bar ── */
[data-testid="stProgress"] > div > div {
    background: linear-gradient(90deg, #6366f1, #8b5cf6) !important;
    border-radius: 4px !important;
}

/* ── Alert / Info boxes ── */
[data-testid="stAlert"] {
    border-radius: 10px !important;
    border: 1px solid rgba(99,102,241,0.3) !important;
}

/* ── Divider ── */
hr { border-color: rgba(99,102,241,0.15) !important; }

/* ── Custom message bubbles ── */
.chat-msg-user {
    background: linear-gradient(135deg, rgba(99,102,241,0.25), rgba(139,92,246,0.15));
    border: 1px solid rgba(99,102,241,0.3);
    border-radius: 16px 16px 4px 16px;
    padding: 1rem 1.25rem;
    margin: 0.5rem 0;
    margin-left: 3rem;
    color: #e2e8f0;
    font-size: 0.95rem;
    line-height: 1.6;
    box-shadow: 0 4px 20px rgba(99,102,241,0.15);
    animation: slideInRight 0.25s ease;
}

.chat-msg-assistant {
    background: linear-gradient(135deg, rgba(15,20,40,0.9), rgba(17,24,39,0.8));
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 16px 16px 16px 4px;
    padding: 1rem 1.25rem;
    margin: 0.5rem 0;
    margin-right: 3rem;
    color: #e2e8f0;
    font-size: 0.95rem;
    line-height: 1.6;
    box-shadow: 0 4px 20px rgba(0,0,0,0.3);
    animation: slideInLeft 0.25s ease;
}

.chat-msg-label-user {
    text-align: right;
    font-size: 0.72rem;
    color: #a5b4fc;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    margin-right: 0.5rem;
    margin-bottom: 0.25rem;
}
.chat-msg-label-assistant {
    font-size: 0.72rem;
    color: #94a3b8;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    margin-left: 0.5rem;
    margin-bottom: 0.25rem;
}

.source-badge {
    display: inline-block;
    background: linear-gradient(135deg, rgba(99,102,241,0.2), rgba(139,92,246,0.2));
    border: 1px solid rgba(99,102,241,0.4);
    color: #a5b4fc;
    padding: 0.2rem 0.6rem;
    border-radius: 20px;
    font-size: 0.78rem;
    font-weight: 500;
    margin-top: 0.5rem;
}

/* ── File chip ── */
.file-chip {
    background: rgba(99,102,241,0.1);
    border: 1px solid rgba(99,102,241,0.25);
    border-radius: 10px;
    padding: 0.6rem 0.875rem;
    margin-bottom: 0.5rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
    transition: all 0.2s ease;
}
.file-chip:hover {
    background: rgba(99,102,241,0.15);
    border-color: rgba(99,102,241,0.4);
}
.file-chip-name {
    font-size: 0.875rem;
    font-weight: 500;
    color: #e2e8f0;
    flex: 1;
}
.file-chip-meta {
    font-size: 0.75rem;
    color: #64748b;
}

/* ── Hero header ── */
.hero-header {
    text-align: center;
    padding: 2rem 1rem 1.5rem;
    background: linear-gradient(135deg, rgba(99,102,241,0.05) 0%, transparent 50%);
    border-radius: 20px;
    margin-bottom: 1.5rem;
    border: 1px solid rgba(99,102,241,0.1);
}
.hero-icon { font-size: 3rem; margin-bottom: 0.75rem; }
.hero-title {
    font-size: 1.75rem;
    font-weight: 700;
    background: linear-gradient(135deg, #a5b4fc, #c4b5fd, #93c5fd);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin-bottom: 0.5rem;
}
.hero-subtitle {
    color: #64748b;
    font-size: 0.9rem;
    font-weight: 400;
}

/* ── Sidebar header ── */
.sidebar-brand {
    padding: 1.5rem 1rem 1rem;
    border-bottom: 1px solid rgba(99,102,241,0.15);
    margin-bottom: 1rem;
}
.sidebar-brand h2 {
    font-size: 1.1rem;
    font-weight: 700;
    color: #a5b4fc;
    margin-bottom: 0.25rem;
}
.sidebar-brand p {
    font-size: 0.78rem;
    color: #475569;
}

/* ── Status dot ── */
.status-dot {
    display: inline-block;
    width: 8px; height: 8px;
    border-radius: 50%;
    margin-right: 6px;
    vertical-align: middle;
}
.status-online { background: #22c55e; box-shadow: 0 0 6px rgba(34,197,94,0.6); }
.status-offline { background: #ef4444; box-shadow: 0 0 6px rgba(239,68,68,0.6); }

/* ── Empty state ── */
.empty-state {
    text-align: center;
    padding: 3rem 2rem;
    color: #475569;
}
.empty-state-icon { font-size: 3rem; margin-bottom: 1rem; opacity: 0.6; }
.empty-state h3 { font-size: 1.1rem; font-weight: 600; color: #64748b; margin-bottom: 0.5rem; }
.empty-state p { font-size: 0.875rem; }

/* ── Sample question cards ── */
.sample-card {
    background: rgba(99,102,241,0.06);
    border: 1px solid rgba(99,102,241,0.15);
    border-radius: 10px;
    padding: 0.625rem 0.875rem;
    color: #94a3b8;
    font-size: 0.85rem;
    cursor: pointer;
    transition: all 0.2s ease;
    margin-bottom: 0.4rem;
    text-align: left;
    width: 100%;
}
.sample-card:hover {
    background: rgba(99,102,241,0.12);
    border-color: rgba(99,102,241,0.35);
    color: #c4b5fd;
    transform: translateX(3px);
}

/* ── Thinking animation ── */
.thinking-dots {
    display: inline-flex;
    gap: 4px;
    align-items: center;
}
.thinking-dot {
    width: 6px; height: 6px;
    background: #6366f1;
    border-radius: 50%;
    animation: bounce 1.2s infinite ease-in-out;
}
.thinking-dot:nth-child(2) { animation-delay: 0.2s; }
.thinking-dot:nth-child(3) { animation-delay: 0.4s; }

@keyframes bounce {
    0%, 80%, 100% { transform: scale(0.6); opacity: 0.4; }
    40% { transform: scale(1); opacity: 1; }
}

@keyframes slideInRight {
    from { opacity: 0; transform: translateX(20px); }
    to   { opacity: 1; transform: translateX(0); }
}
@keyframes slideInLeft {
    from { opacity: 0; transform: translateX(-20px); }
    to   { opacity: 1; transform: translateX(0); }
}

/* ── Metrics ── */
[data-testid="stMetric"] {
    background: rgba(99,102,241,0.06) !important;
    border: 1px solid rgba(99,102,241,0.15) !important;
    border-radius: 12px !important;
    padding: 0.75rem !important;
}
[data-testid="stMetric"] label { color: #64748b !important; font-size: 0.78rem !important; }
[data-testid="stMetric"] [data-testid="stMetricValue"] { color: #a5b4fc !important; font-size: 1.5rem !important; font-weight: 700 !important; }

/* ── Section labels ── */
.section-label {
    font-size: 0.75rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #475569;
    margin-bottom: 0.75rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
}
.section-label::after {
    content: '';
    flex: 1;
    height: 1px;
    background: rgba(99,102,241,0.15);
}

/* ── Chat container ── */
.chat-container {
    max-height: 520px;
    overflow-y: auto;
    padding-right: 4px;
}

/* ── Answer formatting ── */
.answer-text {
    white-space: pre-wrap;
    word-break: break-word;
}
</style>
""", unsafe_allow_html=True)


# ── Session State Initialization ──────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "uploaded_files" not in st.session_state:
    st.session_state.uploaded_files = []   # list of {id, filename, chunk_count, size_bytes}
if "selected_file_ids" not in st.session_state:
    st.session_state.selected_file_ids = set()
if "is_streaming" not in st.session_state:
    st.session_state.is_streaming = False
if "pending_question" not in st.session_state:
    st.session_state.pending_question = None


# ── API Helpers ───────────────────────────────────────────────────────────────
def api_health():
    try:
        r = requests.get(f"{API_BASE}/health", timeout=3)
        return r.ok, r.json() if r.ok else {}
    except Exception:
        return False, {}


def api_list_files():
    try:
        r = requests.get(f"{API_BASE}/files", timeout=5)
        if r.ok:
            return r.json().get("files", [])
    except Exception:
        pass
    return []


def api_upload_files(file_objects):
    """Upload files to the backend. file_objects = list of Streamlit UploadedFile."""
    files_payload = []
    for f in file_objects:
        files_payload.append(("files", (f.name, f.getvalue(), f.type or "application/octet-stream")))
    try:
        r = requests.post(f"{API_BASE}/upload", files=files_payload, timeout=60)
        if r.ok:
            return True, r.json().get("uploaded", [])
        return False, r.json().get("detail", "Upload failed")
    except Exception as e:
        return False, str(e)


def api_delete_file(file_id: str):
    try:
        r = requests.delete(f"{API_BASE}/files/{file_id}", timeout=10)
        return r.ok
    except Exception:
        return False


def api_chat_stream(question: str, file_ids: list):
    """Generator that yields (token_text | None-for-done | error_str)."""
    payload: dict[str, object] = {"question": question}
    if file_ids:
        payload["file_ids"] = file_ids

    try:
        with requests.post(
            f"{API_BASE}/chat/stream",
            json=payload,
            stream=True,
            timeout=60,
        ) as response:
            if not response.ok:
                try:
                    detail = response.json().get("detail", response.text)
                except Exception:
                    detail = response.text
                yield ("error", detail)
                return

            for line in response.iter_lines():
                if not line:
                    continue
                line = line.decode("utf-8", errors="replace")
                if line.startswith("data: "):
                    try:
                        data = json.loads(line[6:])
                        if data.get("type") == "token":
                            yield ("token", data["content"])
                        elif data.get("type") == "done":
                            yield ("done", "")
                        elif data.get("type") == "error":
                            yield ("error", data.get("content", "Unknown error"))
                    except json.JSONDecodeError:
                        pass
    except Exception as e:
        yield ("error", str(e))


def format_bytes(n: int) -> str:
    if n < 1024:
        return f"{n} B"
    elif n < 1024 ** 2:
        return f"{n / 1024:.1f} KB"
    else:
        return f"{n / 1024**2:.1f} MB"


def file_icon(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    return {
        ".pdf": "📕",
        ".docx": "📘", ".doc": "📘",
        ".csv": "📊",
        ".xlsx": "📗", ".xls": "📗",
        ".txt": "📄",
        ".md": "📝",
    }.get(ext, "📎")


def parse_answer_source(text: str):
    """Split response into answer body and source line."""
    lines = text.strip().splitlines()
    answer_lines, source_line = [], ""
    for line in lines:
        if line.strip().lower().startswith("source:"):
            source_line = line.strip()
        else:
            answer_lines.append(line)
    return "\n".join(answer_lines).strip(), source_line


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    # Brand
    st.markdown("""
    <div class="sidebar-brand">
        <h2>🤖 FileAI Assistant</h2>
        <p>RAG-Powered Document Q&A</p>
    </div>
    """, unsafe_allow_html=True)

    # Backend status
    is_online, health_data = api_health()
    if is_online:
        st.markdown(
            f'<p style="font-size:0.8rem; color:#22c55e; margin-bottom:1rem;">'
            f'<span class="status-dot status-online"></span>Backend connected</p>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<p style="font-size:0.8rem; color:#ef4444; margin-bottom:1rem;">'
            '<span class="status-dot status-offline"></span>Backend offline — start FastAPI</p>',
            unsafe_allow_html=True,
        )

    st.divider()

    # ── File Upload ──
    st.markdown('<div class="section-label">📁 Upload Documents</div>', unsafe_allow_html=True)

    uploaded = st.file_uploader(
        "Drop files here or click to browse",
        type=[ext.lstrip(".") for ext in ALLOWED_EXTENSIONS],
        accept_multiple_files=True,
        label_visibility="collapsed",
        key="file_uploader",
    )

    if uploaded:
        if st.button("⬆️  Upload to Index", use_container_width=True):
            with st.spinner("Indexing files…"):
                ok, result = api_upload_files(uploaded)
            if ok:
                # Refresh file list
                st.session_state.uploaded_files = api_list_files()
                st.success(f"✅ Indexed {len(result)} file(s)!")
                time.sleep(0.8)
                st.rerun()
            else:
                st.error(f"Upload failed: {result}")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Indexed Files ──
    st.markdown('<div class="section-label">🗂️ Indexed Files</div>', unsafe_allow_html=True)

    # Refresh file list from server
    server_files = api_list_files()
    if server_files != st.session_state.uploaded_files:
        st.session_state.uploaded_files = server_files
        # Remove stale selected IDs
        valid_ids = {f["id"] for f in server_files}
        st.session_state.selected_file_ids = st.session_state.selected_file_ids & valid_ids

    if not st.session_state.uploaded_files:
        st.markdown(
            '<p style="color:#475569; font-size:0.82rem; text-align:center; '
            'padding:1rem; border:1px dashed rgba(99,102,241,0.15); border-radius:10px;">'
            '📂 No files indexed yet</p>',
            unsafe_allow_html=True,
        )
    else:
        for f in st.session_state.uploaded_files:
            col_check, col_info, col_del = st.columns([0.1, 0.75, 0.15])
            with col_check:
                selected = st.checkbox(
                    "",
                    value=f["id"] in st.session_state.selected_file_ids,
                    key=f"sel_{f['id']}",
                    label_visibility="collapsed",
                )
                if selected:
                    st.session_state.selected_file_ids.add(f["id"])
                else:
                    st.session_state.selected_file_ids.discard(f["id"])

            with col_info:
                st.markdown(
                    f'<div style="padding-top:0.25rem;">'
                    f'<span style="font-size:0.88rem; color:#e2e8f0; font-weight:500;">'
                    f'{file_icon(f["filename"])} {f["filename"]}</span><br>'
                    f'<span style="font-size:0.72rem; color:#475569;">'
                    f'{f["chunk_count"]} chunks · {format_bytes(f["size_bytes"])}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

            with col_del:
                with st.container():
                    st.markdown('<div class="delete-btn">', unsafe_allow_html=True)
                    if st.button("🗑", key=f"del_{f['id']}", help=f"Remove {f['filename']}"):
                        if api_delete_file(f["id"]):
                            st.session_state.uploaded_files = api_list_files()
                            st.session_state.selected_file_ids.discard(f["id"])
                            st.rerun()
                        else:
                            st.error("Delete failed")
                    st.markdown('</div>', unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        # Scope info
        if st.session_state.selected_file_ids:
            n = len(st.session_state.selected_file_ids)
            st.markdown(
                f'<p style="font-size:0.78rem; color:#a5b4fc; background:rgba(99,102,241,0.1); '
                f'padding:0.4rem 0.75rem; border-radius:6px; margin-bottom:0;">'
                f'🎯 Querying <strong>{n}</strong> selected file(s)</p>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<p style="font-size:0.78rem; color:#64748b; background:rgba(255,255,255,0.03); '
                'padding:0.4rem 0.75rem; border-radius:6px; margin-bottom:0;">'
                '🔍 Querying all files</p>',
                unsafe_allow_html=True,
            )

    st.divider()

    # ── Stats ──
    if st.session_state.uploaded_files:
        total_chunks = sum(f["chunk_count"] for f in st.session_state.uploaded_files)
        total_size = sum(f["size_bytes"] for f in st.session_state.uploaded_files)
        c1, c2 = st.columns(2)
        c1.metric("Files", len(st.session_state.uploaded_files))
        c2.metric("Chunks", total_chunks)
        st.markdown(
            f'<p style="font-size:0.75rem; color:#475569; text-align:center; margin-top:0.25rem;">'
            f'Total size: {format_bytes(total_size)}</p>',
            unsafe_allow_html=True,
        )
        st.divider()

    # ── Clear chat ──
    if st.session_state.messages:
        if st.button("🗑️  Clear Chat", use_container_width=True):
            st.session_state.messages = []
            st.rerun()


# ── Main Area ─────────────────────────────────────────────────────────────────

# Hero header
st.markdown("""
<div class="hero-header">
    <div class="hero-icon">🤖</div>
    <div class="hero-title">FileAI Assistant</div>
    <div class="hero-subtitle">Ask questions — get answers — only from your documents</div>
</div>
""", unsafe_allow_html=True)

# ── Chat History ──────────────────────────────────────────────────────────────
if not st.session_state.messages:
    # Empty state + sample questions
    st.markdown("""
    <div class="empty-state">
        <div class="empty-state-icon">💬</div>
        <h3>Start a conversation</h3>
        <p>Upload a document in the sidebar, then ask anything about it.</p>
    </div>
    """, unsafe_allow_html=True)

    if st.session_state.uploaded_files:
        st.markdown('<div class="section-label" style="margin-top:1.5rem;">💡 Try asking</div>', unsafe_allow_html=True)
        for q in SAMPLE_QUESTIONS:
            if st.button(q, key=f"sample_{q}", use_container_width=True):
                st.session_state.pending_question = q.split(" ", 1)[1]  # strip emoji
                st.rerun()
else:
    # Render all messages
    for msg in st.session_state.messages:
        role = msg["role"]
        content = msg["content"]

        if role == "user":
            st.markdown(
                f'<div class="chat-msg-label-user">You</div>'
                f'<div class="chat-msg-user">{content}</div>',
                unsafe_allow_html=True,
            )
        else:
            answer_body, source_line = parse_answer_source(content)
            st.markdown('<div class="chat-msg-label-assistant">🤖 FileAI</div>', unsafe_allow_html=True)
            source_html = (
                f'<br><span class="source-badge">📌 {source_line}</span>'
                if source_line else ""
            )
            st.markdown(
                f'<div class="chat-msg-assistant">'
                f'<span class="answer-text">{answer_body}</span>'
                f'{source_html}'
                f'</div>',
                unsafe_allow_html=True,
            )

st.markdown("<br>", unsafe_allow_html=True)

# ── Input Area ────────────────────────────────────────────────────────────────
st.markdown('<div class="section-label">✏️ Ask a question</div>', unsafe_allow_html=True)

input_col, btn_col = st.columns([0.85, 0.15])

with input_col:
    question = st.text_input(
        "question_input",
        value=st.session_state.pending_question or "",
        placeholder="Type your question here… (e.g. What is the main conclusion?)",
        label_visibility="collapsed",
        key="question_input",
    )

with btn_col:
    send_clicked = st.button("Send ➤", use_container_width=True, key="send_btn")

# Clear pending question after it's been loaded into the input
if st.session_state.pending_question:
    st.session_state.pending_question = None

# ── Handle Send ───────────────────────────────────────────────────────────────
trigger = send_clicked or (question and st.session_state.get("_enter_pressed"))

if send_clicked and (question or "").strip():
    if not st.session_state.uploaded_files:
        st.warning("⚠️  Please upload at least one document first.")
    elif not is_online:
        st.error("❌  Backend is offline. Start the FastAPI server and refresh.")
    else:
        # Add user message
        st.session_state.messages.append({"role": "user", "content": (question or "").strip()})

        # Stream assistant response
        file_ids = list(st.session_state.selected_file_ids) if st.session_state.selected_file_ids else []

        st.markdown('<div class="chat-msg-label-assistant">🤖 FileAI</div>', unsafe_allow_html=True)
        response_placeholder = st.empty()
        response_placeholder.markdown(
            '<div class="chat-msg-assistant">'
            '<div class="thinking-dots">'
            '<div class="thinking-dot"></div>'
            '<div class="thinking-dot"></div>'
            '<div class="thinking-dot"></div>'
            '</div></div>',
            unsafe_allow_html=True,
        )

        full_response = ""
        had_error = False

        for event_type, content in api_chat_stream((question or "").strip(), file_ids):
            if event_type == "token":
                full_response += content
                answer_body, source_line = parse_answer_source(full_response)
                source_html = (
                    f'<br><span class="source-badge">📌 {source_line}</span>'
                    if source_line else ""
                )
                response_placeholder.markdown(
                    f'<div class="chat-msg-assistant">'
                    f'<span class="answer-text">{answer_body}</span>'
                    f'{source_html}▌</div>',
                    unsafe_allow_html=True,
                )
            elif event_type == "done":
                answer_body, source_line = parse_answer_source(full_response)
                source_html = (
                    f'<br><span class="source-badge">📌 {source_line}</span>'
                    if source_line else ""
                )
                response_placeholder.markdown(
                    f'<div class="chat-msg-assistant">'
                    f'<span class="answer-text">{answer_body}</span>'
                    f'{source_html}</div>',
                    unsafe_allow_html=True,
                )
            elif event_type == "error":
                had_error = True
                response_placeholder.error(f"❌ {content}")
                break

        if not had_error and full_response:
            st.session_state.messages.append({"role": "assistant", "content": full_response})

        st.rerun()
