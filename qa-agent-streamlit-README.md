# qa-agent-streamlit

A Python chat interface for a QA automation AI agent, built with Streamlit.

Part of the [pythonAIworkflow](https://github.com/mackrolewicz/pythonAIworkflow)
monorepo, extracted as a standalone UI. Requires
[qa-agent-core](https://github.com/mackrolewicz/qa-agent-core) running as
the backend.

## What it does

Two tabs:

**Chat tab**
- Conversation with the QA agent via chat bubbles
- Session memory — agent remembers context across turns
- Spinner while agent is thinking
- Clear conversation button
- Graceful error message if the backend is unreachable

**Knowledge Base tab**
- Shows whether the RAG index exists and when it was last updated
- Search box — runs a similarity query and shows matching chunks
- File uploader — upload a `.md` file and ingest it into ChromaDB

## Tech stack

| | |
|---|---|
| UI framework | Streamlit |
| HTTP client | httpx |
| Language | Python |

## Project structure

```
.
├── app.py           # Streamlit entry point (two tabs)
└── requirements.txt
```

## Quick start

### Prerequisites
- Python 3.10+
- [qa-agent-core](https://github.com/mackrolewicz/qa-agent-core) running
  on `http://localhost:8000`

### 1. Install dependencies
```bash
python -m venv venv
source venv/Scripts/activate   # Windows Git Bash
pip install -r requirements.txt
```

### 2. Start the backend first
```bash
# In a separate terminal, from qa-agent-core:
uvicorn api.main:app --reload
```

### 3. Run the UI
```bash
streamlit run app.py
```

Opens at `http://localhost:8501`.

## How it connects to the backend

All chat messages go through the backend API:

```
Browser (Streamlit) → POST http://localhost:8000/chat → qa-agent-core
```

Knowledge base search and file ingestion call `rag.py` functions directly
(ChromaDB must be accessible locally — same machine as the UI).

To change the backend URL, update `API_URL` at the top of `app.py`:

```python
API_URL = "http://localhost:8000/chat"
```

## Related repos

| Repo | Description |
|---|---|
| [qa-agent-core](https://github.com/mackrolewicz/qa-agent-core) | Backend — required to run this UI |
| [qa-chatbot-nextjs](https://github.com/mackrolewicz/qa-chatbot-nextjs) | Alternative Next.js UI with streaming |
| [pythonAIworkflow](https://github.com/mackrolewicz/pythonAIworkflow) | Full monorepo |
