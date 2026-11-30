# IntelligentDocu

Ask questions about your own PDF and TXT documents and get answers with citations
(file name and page). Retrieval is hybrid-ready (dense Voyage embeddings + FAISS, BM25
baseline). Answers come from Google Gemini and are restricted to the retrieved text.

## Features
- Upload PDF/TXT (max 20 MB each, duplicate file names or identical content rejected with HTTP 409)
- Page-aware chunking (500 words, 100 overlap)
- Dense retrieval (Voyage `voyage-4-lite`, FAISS) and a BM25 baseline
- Conversation memory per `session_id` with follow-up question rewriting
- Answers cite sources `[S1]`, abstain when the documents do not contain the answer
- Conflicting sources are reported side by side instead of silently picking one
- Streamlit UI and FastAPI backend, offline test suite (no keys needed)

## Quick start
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r frontend/requirements.txt
cp .env.example .env        # add your own keys (.env.example is a hidden dotfile: use `ls -a`; it holds two placeholder lines)
uvicorn app.api.main:app --port 8000
# second terminal
streamlit run frontend/app.py
```
The `sample_docs/` folder is complete in a clean clone: 4 txt files and 3 small plain-text-structure PDFs (no generation step needed). `python sample_docs/make_sample_pdfs.py` only regenerates the PDFs. Try the neutral files in `sample_docs/` (upload them in the UI). Or index from the
command line: `python -m app.retrieval.index_documents sample_docs` (about 45 s on a free Voyage key).

## API
| Route | Purpose |
|---|---|
| GET /health | status and number of indexed chunks |
| GET /documents | indexed documents |
| POST /upload | multipart field `files` |
| POST /ask | `{question, session_id}` -> answer, sources, retrieval_query |
| DELETE /session/{id} | clear conversation memory |

Errors: 503 + `Retry-After` when Gemini is unavailable or the Voyage rate limit is hit;
never a stack trace.

## Tests
```bash
pip install -r requirements-dev.txt
pytest                      # offline, uses fakes, no keys
python -m evaluation.compare_retrievers   # BM25 only, no keys
```
Live provider tests live in `tests/live/` and skip without keys.

## Docs
- docs/ARCHITECTURE.md  - diagram and data flow
- docs/TECHNICAL_DECISIONS.md - chunking, embeddings, failure causes, hallucination control
- docs/EVALUATION_REPORT.md - measured results and honest limits
- docs/TROUBLESHOOTING.md
- docs/REQUIREMENTS_MAPPING.md - the 8 deliverables mapped to artifacts and verification status
- docs/DEMO.md - demonstration: live transcript, offline demo, how to run

## Notes
- `data/documents/` and `data/index/` are created on first use (empty folders are not stored in the repo).
- A real-provider browser run (upload, indexing, cited answers, abstentions) was recorded on 30 Nov 2026; see docs/DEMO.md.
- `python demo/offline_demo_server.py` runs the API with a MOCK embedder and extractive generator (no keys, no network) so the UI can be shown offline. Its answers are labelled and are not Gemini output. What was tested with real providers is in docs/EVALUATION_REPORT.md.

## Privacy
No documents, indexes or keys are shipped. Your uploads stay in `data/` (git-ignored).
