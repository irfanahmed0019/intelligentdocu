# IntelligentDocu Website

A Streamlit frontend for the existing IntelligentDocu FastAPI RAG backend.

## What works

- Sidebar navigation: Overview, Ask documents, Document library, Evaluations, Settings
- Multiple PDF/TXT upload to `POST /upload` using the multipart field name `files`
- Question submission to `POST /ask` with `question` and `session_id`
- Source/citation display when the API returns `sources`, `citations`, or `references`
- Quick prompt buttons
- New conversation button
- Clear conversation using `DELETE /session/{session_id}` when that route exists
- Retrieval report cards and JSON download buttons for local evaluation files
- API route discovery through FastAPI's `/openapi.json`

## Requirements

Run from the root of your existing `IntelligentDocu` project, with its virtual environment activated.

```bash
python -m pip install -r frontend/requirements.txt
```

## Run

Terminal 1, start the existing backend:

```bash
uvicorn app.api.main:app --reload
```

Terminal 2, start this website:

```bash
streamlit run frontend/app.py
```

Open the URL printed by Streamlit, usually http://localhost:8501.

## Important backend contract

This frontend intentionally uses the backend you already built. It expects:

- `POST /upload`: multipart form field `files` (multiple files)
- `POST /ask`: JSON body with `question` and `session_id`
- Optional `DELETE /session/{session_id}`: clear conversation

The frontend discovers optional routes using `/openapi.json`. It does not assume that a document-list or health endpoint exists. If your `/ask` schema uses different field names, update the JSON body in `frontend/app.py` in `ask_backend()` to match your actual `app/api/schemas.py`.

The upload endpoint should return JSON. The ask endpoint should return an `answer` field and ideally `answered` plus `sources`. Source objects can use `source`/`filename` and `page_number`/`page`.

## Notes

- The website does not fabricate answers, metrics, or indexed document counts.
- Evaluation cards read `evaluation/retrieval_results.json` and `evaluation/bm25_results.json`.
- The Document Library page displays a live listing only if your backend exposes `GET /documents`, `GET /files`, or `GET /document`. Otherwise it clearly says the listing endpoint is not available.
- Conversation messages are stored in Streamlit session state. They are not a permanent chat database.
- For security, do not expose this development server publicly without adding authentication, upload limits, and deployment hardening.
