from __future__ import annotations

import json
import os
import uuid
from pathlib import Path
from typing import Any

import requests
import streamlit as st


# ============================================================
# IntelligentDocu frontend
# Talks to the existing FastAPI backend. It does not implement
# a second RAG pipeline.
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent
API_URL = os.getenv("INTELLIGENTDOCU_API", "http://127.0.0.1:8000").rstrip("/")
REQUEST_TIMEOUT = int(os.getenv("INTELLIGENTDOCU_TIMEOUT", "180"))
# Indexing waits between Voyage free-tier batches, so uploads need longer.
UPLOAD_TIMEOUT = int(os.getenv("INTELLIGENTDOCU_UPLOAD_TIMEOUT", "900"))

st.set_page_config(
    page_title="IntelligentDocu",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------------------------- Styling ---------------------------

st.markdown("""
<style>

/* Main page */
.stApp {
    background: #F7F8FC;
}

/* Main content headings */
.hero {
    font-size: clamp(28px, 3vw, 40px);
    font-weight: 800;
    color: #111936 !important;
    letter-spacing: -1px;
    margin-bottom: 5px;
}

.subhero {
    color: #596582 !important;
    font-size: 17px;
    margin-bottom: 22px;
}

/* Cards */
.panel {
    background: #FFFFFF;
    border: 1px solid #E1E5F0;
    border-radius: 16px;
    padding: 20px;
    margin-bottom: 14px;
}

/* Make captions readable */
[data-testid="stCaptionContainer"] p {
    color: #65708C !important;
}

/* Main content text */
.main p,
.main label,
.main li {
    color: #26324F;
}

/* Buttons */
.stButton > button {
    border-radius: 10px;
    font-weight: 600;
    min-height: 40px;
}

/* Chat messages */
[data-testid="stChatMessage"] {
    border-radius: 14px;
}

/* Metrics */
[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E1E5F0;
    padding: 14px;
    border-radius: 14px;
}

/* Footer */
footer {
    visibility: hidden;
}

</style>
""", unsafe_allow_html=True)


# ------------------------ Session state ------------------------

defaults = {
    "session_id": str(uuid.uuid4()),
    "messages": [],
    "page": "Ask documents",
    "activity": [],
    "last_api_error": None,
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# -------------------------- API helpers -------------------------

def api_request(method: str, path: str, **kwargs) -> Any:
    """Call the backend and surface useful HTTP errors."""
    url = f"{API_URL}{path}"
    kwargs.setdefault("timeout", REQUEST_TIMEOUT)
    try:
        response = requests.request(method, url, **kwargs)
        response.raise_for_status()
    except requests.HTTPError as exc:
        detail = ""
        try:
            payload = exc.response.json()
            detail = payload.get("detail", payload)
        except Exception:
            detail = exc.response.text[:500] if exc.response is not None else str(exc)
        status = exc.response.status_code if exc.response is not None else "?"
        raise RuntimeError(f"API returned HTTP {status}: {detail}") from exc
    except requests.RequestException as exc:
        raise RuntimeError(
            f"Cannot reach the FastAPI backend at {API_URL}. "
            "Start it in another terminal, then refresh this page."
        ) from exc

    if not response.content:
        return {}
    try:
        return response.json()
    except ValueError:
        return {"message": response.text}


def get_openapi() -> dict:
    try:
        result = api_request("GET", "/openapi.json", timeout=8)
        return result if isinstance(result, dict) else {}
    except Exception:
        return {}


def discover_route(openapi: dict, candidates: list[tuple[str, str]]) -> str | None:
    paths = openapi.get("paths", {})
    for path, method in candidates:
        item = paths.get(path, {})
        if method.lower() in item:
            return path
    return None


def health_status(openapi: dict) -> tuple[bool, str]:
    paths = openapi.get("paths", {})
    candidates = ["/health", "/"]
    for path in candidates:
        if path in paths and "get" in paths[path]:
            try:
                payload = api_request("GET", path, timeout=5)
                return True, str(payload.get("status", payload.get("message", "API reachable")))
            except Exception:
                pass
    # A reachable OpenAPI document proves the API server is running,
    # even if it has no dedicated health endpoint.
    if openapi:
        return True, "API reachable (OpenAPI)"
    try:
        api_request("GET", "/openapi.json", timeout=5)
        return True, "API reachable"
    except Exception as exc:
        return False, str(exc)


def activity(message: str) -> None:
    st.session_state.activity.insert(0, message)
    st.session_state.activity = st.session_state.activity[:8]


def normalise_sources(payload: Any) -> list[dict]:
    if not isinstance(payload, dict):
        return []
    raw = payload.get("sources", payload.get("citations", payload.get("references", [])))
    if isinstance(raw, dict):
        raw = [raw]
    if not isinstance(raw, list):
        return []
    output = []
    for item in raw:
        if isinstance(item, str):
            output.append({"source": item, "page_number": None})
        elif isinstance(item, dict):
            output.append({
                "source": item.get("source", item.get("filename", item.get("document", "Source"))),
                "page_number": item.get("page_number", item.get("page", item.get("page_num"))),
                "chunk_id": item.get("chunk_id"),
            })
    return output


def ask_backend(question: str) -> None:
    question = question.strip()
    if not question:
        return

    st.session_state.messages.append({"role": "user", "content": question})
    with st.spinner("Searching your documents and preparing an answer..."):
        try:
            payload = api_request(
                "POST",
                "/ask",
                json={
                    "question": question,
                    "session_id": st.session_state.session_id,
                },
            )
            answer = payload.get("answer", payload.get("response", payload.get("message", "")))
            if not answer:
                answer = "The backend returned a response without an answer field."
            answered = payload.get("answered", payload.get("is_answerable", True))
            st.session_state.messages.append({
                "role": "assistant",
                "content": str(answer),
                "answered": bool(answered),
                "sources": normalise_sources(payload),
                "retrieval_query": payload.get("retrieval_query"),
            })
            activity("Answered a document question")
            st.session_state.last_api_error = None
        except Exception as exc:
            st.session_state.messages.append({
                "role": "assistant",
                "content": str(exc),
                "answered": False,
                "sources": [],
                "retrieval_query": None,
            })
            st.session_state.last_api_error = str(exc)


def render_chat() -> None:
    if not st.session_state.messages:
        st.info("Ask a question about your indexed PDFs and TXT files. Your answers should be grounded in retrieved passages.")
        return

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant":
                if not msg.get("answered", True):
                    st.warning("The system did not confirm a supported answer.")
                sources = msg.get("sources", [])
                if sources:
                    st.markdown("**Sources**")
                    for source in sources:
                        label = str(source.get("source", "Source"))
                        page = source.get("page_number")
                        if page is not None:
                            label += f" · Page {page}"
                        st.caption(f"📄 {label}")
                if msg.get("retrieval_query"):
                    with st.expander("Retrieval query"):
                        st.code(msg["retrieval_query"])


# -------------------------- Sidebar -----------------------------

with st.sidebar:
    st.markdown("## 📚 IntelligentDocu")
    st.caption("AI document Q&A with retrieval-augmented generation")
    st.divider()

    pages = ["Overview", "Ask documents", "Document library", "Evaluations", "Settings"]
    selected = st.radio(
        "Navigation",
        pages,
        index=pages.index(st.session_state.page),
        label_visibility="collapsed",
        key="navigation",
    )
    st.session_state.page = selected

    st.divider()
    if st.button("＋ New conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.session_id = str(uuid.uuid4())
        activity("Started a new conversation")
        st.rerun()

    st.caption("Personal workspace")
    st.caption("IntelligentDocu · Local development")


# ----------------------- Shared backend state -------------------

openapi = get_openapi()
is_online, health_message = health_status(openapi)
upload_path = discover_route(openapi, [("/upload", "post")]) or "/upload"
ask_path = discover_route(openapi, [("/ask", "post")]) or "/ask"
delete_session_path = discover_route(
    openapi,
    [("/session/{session_id}", "delete")],
)
document_list_path = discover_route(
    openapi,
    [("/documents", "get"), ("/files", "get"), ("/document", "get")],
)

# ------------------------------ Header --------------------------

st.markdown('<div class="hero">Your documents. One conversation.</div>', unsafe_allow_html=True)
st.markdown('<div class="subhero">Ask questions and get answers grounded in your files.</div>', unsafe_allow_html=True)

status_col, refresh_col = st.columns([5, 1])
with status_col:
    if is_online:
        st.success(f"● RAG backend online · {health_message}")
    else:
        st.error(f"Backend offline · {health_message}")
with refresh_col:
    if st.button("↻ Refresh", use_container_width=True):
        st.rerun()


# ------------------------------ Overview ------------------------

if st.session_state.page == "Overview":
    st.subheader("Workspace overview")
    c1, c2, c3 = st.columns(3)
    c1.metric("Questions in this session", sum(m["role"] == "user" for m in st.session_state.messages))
    c2.metric("Indexed files", "See library")
    c3.metric("Backend", "Online" if is_online else "Offline")

    st.markdown("### Get started")
    st.write("1. Upload one or more PDF/TXT documents.")
    st.write("2. Ask a question in the document assistant.")
    st.write("3. Inspect the source citations and retrieval evaluation.")
    if st.button("Open document assistant", type="primary"):
        st.session_state.page = "Ask documents"
        st.rerun()


# --------------------------- Ask documents ----------------------

elif st.session_state.page == "Ask documents":
    chat_col, side_col = st.columns([1.65, 1], gap="large")

    with chat_col:
        with st.container(border=True):
            st.markdown("### ✨ DOCUMENT ASSISTANT")
            st.caption(f"Conversation ID: {st.session_state.session_id[:8]}…")
            chat_box = st.container(height=480)
            with chat_box:
                render_chat()

            st.markdown("**Quick prompts**")
            q1, q2, q3 = st.columns(3)
            quick_prompts = [
                "Summarize the main points in my documents.",
                "Find important definitions in my documents.",
                "What are the key concepts in my documents?",
            ]
            for col, prompt in zip([q1, q2, q3], quick_prompts):
                with col:
                    if st.button(
                        ["Summarize", "Find definitions", "Key concepts"][quick_prompts.index(prompt)],
                        use_container_width=True,
                        key=f"quick_{quick_prompts.index(prompt)}",
                    ):
                        ask_backend(prompt)
                        st.rerun()

            prompt = st.chat_input("Ask a question about your documents...", key="question_input")
            if prompt:
                ask_backend(prompt)
                st.rerun()

    with side_col:
        with st.container(border=True):
            st.markdown("### 📁 Document library")
            st.caption("PDF and TXT · Multiple files supported")
            uploaded = st.file_uploader(
                "Choose documents",
                type=["pdf", "txt"],
                accept_multiple_files=True,
                key="document_upload",
            )
            if uploaded:
                st.caption(f"{len(uploaded)} file(s) selected")
                for item in uploaded:
                    st.write(f"📄 {item.name} · {item.size:,} bytes")

                if st.button("Upload and index", type="primary", use_container_width=True):
                    files = [
                        ("files", (item.name, item.getvalue(), item.type or "application/octet-stream"))
                        for item in uploaded
                    ]
                    try:
                        with st.spinner("Uploading, extracting, chunking and indexing..."):
                            result = api_request("POST", upload_path, files=files, timeout=UPLOAD_TIMEOUT)
                        st.success(result.get("message", "Upload request completed."))
                        if result:
                            with st.expander("Upload response"):
                                st.json(result)
                        activity("Uploaded and indexed documents")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))

        with st.container(border=True):
            st.markdown("### 🧠 Answer details")
            last_answer = next(
                (m for m in reversed(st.session_state.messages) if m["role"] == "assistant"),
                None,
            )
            if last_answer:
                st.metric("Source passages returned", len(last_answer.get("sources", [])))
                if last_answer.get("answered"):
                    st.success("Answer returned by backend")
                else:
                    st.warning("No supported answer confirmed")
            else:
                st.caption("Ask a question to see its source information.")

        with st.container(border=True):
            st.markdown("### 🕒 Recent activity")
            if st.session_state.activity:
                for entry in st.session_state.activity:
                    st.write(f"✓ {entry}")
            else:
                st.caption("No activity yet.")


# ------------------------- Document library ----------------------

elif st.session_state.page == "Document library":
    st.subheader("Document library")
    st.write("Upload and index files from the Ask documents page.")
    if document_list_path:
        try:
            payload = api_request("GET", document_list_path)
            st.json(payload)
        except Exception as exc:
            st.warning(f"Could not load document listing: {exc}")
    else:
        st.info(
            "Your current API does not expose a document-list endpoint. "
            "The upload and question-answering features can still work. "
            "To show a live library here, add a GET /documents endpoint to FastAPI."
        )


# ----------------------------- Evaluations -----------------------

elif st.session_state.page == "Evaluations":
    st.subheader("Retrieval evaluation")
    st.caption("These values are read from your saved local evaluation reports.")
    report_paths = {
        "FAISS / dense retrieval": BASE_DIR / "evaluation" / "retrieval_results.json",
        "BM25 retrieval": BASE_DIR / "evaluation" / "bm25_results.json",
    }

    cols = st.columns(2)
    for col, (label, path) in zip(cols, report_paths.items()):
        with col:
            with st.container(border=True):
                st.markdown(f"### {label}")
                if path.exists():
                    try:
                        report = json.loads(path.read_text(encoding="utf-8"))
                        st.metric("Hit@5", f"{float(report.get('hit_at_5', 0)):.4f}")
                        st.metric("MRR@5", f"{float(report.get('mrr_at_5', 0)):.4f}")
                        st.write(
                            f"Completed: {report.get('completed_queries', report.get('total_queries', 'unknown'))}"
                        )
                        st.download_button(
                            "Download report",
                            data=path.read_bytes(),
                            file_name=path.name,
                            mime="application/json",
                            use_container_width=True,
                            key=f"download_{path.stem}",
                        )
                    except Exception as exc:
                        st.error(f"Could not read report: {exc}")
                else:
                    st.info(f"{path.name} has not been generated yet.")

    st.divider()
    st.markdown("**Run evaluation from your project terminal**")
    st.code("python -m evaluation.run_evaluation")
    st.caption("The evaluation command may call the embedding provider and can be subject to its API rate limits.")


# ------------------------------- Settings ------------------------

elif st.session_state.page == "Settings":
    st.subheader("Settings")
    st.markdown("### Backend")
    st.code(API_URL)
    st.write("Status:", "Online" if is_online else "Offline")
    with st.expander("Discovered API routes"):
        st.json(openapi.get("paths", {}))

    st.divider()
    st.markdown("### Conversation")
    st.caption(f"Session ID: {st.session_state.session_id}")
    if st.button("Clear conversation", type="secondary"):
        try:
            if delete_session_path:
                route = delete_session_path.replace(
                    "{session_id}", st.session_state.session_id
                )
                api_request("DELETE", route)
            st.session_state.messages = []
            st.session_state.session_id = str(uuid.uuid4())
            activity("Cleared conversation")
            st.success("Conversation cleared.")
            st.rerun()
        except Exception as exc:
            st.error(f"Could not clear conversation: {exc}")

    st.divider()
    st.markdown("### Configuration")
    st.caption("Set INTELLIGENTDOCU_API to change the FastAPI base URL.")


# -------------------------------- Footer --------------------------

st.divider()
st.caption("IntelligentDocu · Document retrieval and question answering")
