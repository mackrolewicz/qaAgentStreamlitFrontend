"""Streamlit UI for the QA Automation Agent.

Run with `streamlit run frontend/app.py` from the repo root. The Chat tab
talks to the agent over HTTP, so `uvicorn api.main:app` must also be running
(also started from the repo root) for it to work — both processes rely on
relative paths (`rag.CHROMA_DIR`, `knowledge/uploads/`) resolving against the
repo root.
"""

from __future__ import annotations

import logging
import sys
import uuid
from datetime import datetime
from pathlib import Path

import httpx
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import rag

logger = logging.getLogger(__name__)

API_URL = "http://localhost:8000/chat"
UPLOAD_DIR = Path("knowledge/uploads")
HTTP_TIMEOUT = 30.0


def call_chat_api(message: str, session_id: str) -> str:
    """Send one chat turn to the FastAPI /chat endpoint and return the reply."""
    resp = httpx.post(
        API_URL,
        json={"message": message, "session_id": session_id},
        timeout=HTTP_TIMEOUT,
    )
    resp.raise_for_status()
    return str(resp.json()["response"])


if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "chat_history" not in st.session_state:
    st.session_state.chat_history: list[dict[str, str]] = []

st.title("QA Automation Agent")

tab_chat, tab_kb = st.tabs(["Chat", "Knowledge Base"])

with tab_chat:
    if st.button("Clear conversation"):
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.chat_history = []
        st.rerun()

    for turn in st.session_state.chat_history:
        with st.chat_message(turn["role"]):
            st.markdown(turn["content"])

    user_input = st.chat_input("Ask the QA agent something...")
    if user_input:
        st.session_state.chat_history.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        with st.spinner("Agent is thinking..."):
            try:
                reply = call_chat_api(user_input, st.session_state.session_id)
            except (
                httpx.ConnectError,
                httpx.TimeoutException,
                httpx.HTTPStatusError,
                httpx.HTTPError,
            ) as exc:
                logger.exception("Chat API call failed")
                detail = ""
                if isinstance(exc, httpx.HTTPStatusError):
                    detail = f" ({exc.response.status_code}: {exc.response.text})"
                st.error(
                    "Could not reach the agent server — is "
                    f"`uvicorn api.main:app` running?{detail}"
                )
            else:
                st.session_state.chat_history.append(
                    {"role": "assistant", "content": reply}
                )
                with st.chat_message("assistant"):
                    st.markdown(reply)

with tab_kb:
    chroma_path = Path(rag.CHROMA_DIR)
    if chroma_path.exists():
        st.success("Knowledge base found.")
        last_indexed = datetime.fromtimestamp(chroma_path.stat().st_mtime)
        st.caption(f"Last indexed: {last_indexed}")
    else:
        st.warning("No knowledge base found — ingest documents first.")

    st.subheader("Search")
    search_question = st.text_input("Search the knowledge base")
    if st.button("Search"):
        try:
            results = rag.query(search_question, k=3)
        except Exception as exc:
            logger.exception("Knowledge base search failed")
            st.error(f"Search failed: {exc}")
        else:
            if not results:
                st.info("No results found.")
            for i, chunk in enumerate(results, 1):
                with st.expander(f"Result {i}"):
                    st.write(chunk)

    st.subheader("Upload & Ingest")
    uploaded_file = st.file_uploader("Upload a markdown file", type=["md"])
    if uploaded_file is not None and st.button("Ingest"):
        upload_subdir = UPLOAD_DIR / str(uuid.uuid4())
        upload_subdir.mkdir(parents=True, exist_ok=True)
        target_path = upload_subdir / uploaded_file.name
        target_path.write_bytes(uploaded_file.getvalue())

        try:
            count = rag.ingest(str(upload_subdir))
        except Exception as exc:
            logger.exception("Knowledge base ingest failed")
            st.error(f"Ingest failed: {exc}")
        else:
            if count > 0:
                st.success(f"Ingested {count} chunks")
            else:
                st.warning("No chunks were ingested — check the file content.")
