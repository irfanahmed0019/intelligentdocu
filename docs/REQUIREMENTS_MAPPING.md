# Requirements mapping

Status words: **Verified** = run and observed, evidence type in brackets.
**Implemented** = code exists and is unit-tested, not proven end to end with real providers.
Evidence labels: LIVE = real Voyage/Gemini calls, BROWSER = real Chrome UI run,
OFFLINE = automated tests with fakes, LOCAL = no-network check.
Main live run: 2026-11-30. Offline suite: 50 passed, 2 live-only tests skipped.

## Functional requirements

| # | Requirement | Where | Status |
|---|---|---|---|
| 1 | Upload multiple PDF and TXT documents | `POST /upload`, `frontend/app.py` | Verified [LIVE+BROWSER: 7 files in one upload, indexed in 46 s] |
| 2 | Extract and preprocess content | `app/ingestion/pdf_loader.py`, `txt_loader.py` | Verified [LIVE for text PDFs/TXT; OCR path implemented, OFFLINE-tested with a stub, not exercised on real scans] |
| 3 | Chunking strategy for semantic retrieval | `app/ingestion/chunker.py` (500 words, 100 overlap, source/page/word-range metadata) | Verified [OFFLINE + LIVE index] |
| 4 | Embeddings in a vector database | `app/retrieval/embedder.py`, `vector_store.py` (Voyage voyage-4-lite, FAISS IndexFlatIP, persisted to `data/index/`) | Verified [LIVE: 12 chunks embedded and reloaded] |
| 5 | Retrieve relevant chunks per query | `app/retrieval/retriever.py` | Verified [LIVE: Hit@5 1.00 over 15 answerable queries, small corpus] |
| 6 | LLM answers from retrieved context | `app/generation/generator.py` (Gemini, JSON schema, citation validation) | Verified [LIVE: 17/17 queries answered or abstained correctly] |
| 7 | Source references / citations | source IDs `[S1]` validated against retrieved chunks; shown in API and UI | Verified [LIVE+BROWSER: citations with file and page] |
| 8 | Conversational context for follow-ups | `app/generation/conversation.py`, `query_rewriter.py`, per-session memory | Verified [LIVE+BROWSER: "What about the warranty?" resolved against history] |
| 9 | Identify unanswerable questions | prompt rules + `answered=false` path | Verified [LIVE: 2/2 abstentions, plus browser case] |
| 10 | Avoid unsupported answers | citations re-validated; an answer without a valid citation is treated as unanswered | Verified [LIVE abstentions + OFFLINE tests] |

## Technical requirements

Python backend (FastAPI) and Streamlit UI; Voyage embedding model; FAISS vector store;
Gemini for generation; modular pipeline (`ingestion` / `retrieval` / `generation` / `api`);
word-window chunking with overlap; structured JSON responses and typed errors throughout;
functionality exposed through both the REST API and the UI. All verified by the offline
suite plus the live run above.

## Reasoning and technical challenges

| # | Question | Where answered |
|---|---|---|
| 1 | Why this chunking strategy | `docs/TECHNICAL_DECISIONS.md` decision 1 |
| 2 | Why this embedding model | decision 2 |
| 3 | How relevance of chunks is determined | cosine similarity over normalized embeddings, section in decision 3 |
| 4 | Causes of incorrect retrieval | "Failure causes" section |
| 5 | Reducing hallucinations | "Hallucination control" section + `app/generation/generator.py` |
| 6 | Alternative retrieval approach compared | BM25 baseline, `evaluation/compare_retrievers.py`, results in `docs/EVALUATION_REPORT.md` |
| 7 | Duplicate / conflicting documents | duplicates rejected by content hash (HTTP 409); conflicts surfaced side by side, verified live on the two library-rule files |

## Evaluation requirements

| Requirement | Where | Status |
|---|---|---|
| Retrieval quality on 10+ representative queries | 17 queries, `docs/EVALUATION_REPORT.md` section 1 | Verified [LIVE] |
| Answers supported by retrieved sources | all 17 live answers hand-checked, section 2 | Verified [LIVE, manual] |
| Behaviour when the answer is unavailable | section 3 | Verified [LIVE] |
| At least three failure / edge cases | section 4 (rate limit, duplicate upload, cleared-memory follow-up, garbage input) | Verified [mix of LIVE and OFFLINE] |
| How retrieval could be improved | section 6 | Documented |

## Expected deliverables

| # | Deliverable | Artifact | Status |
|---|---|---|---|
| 1 | Working RAG application | `app/`, `frontend/app.py` | Verified [LIVE+BROWSER 2026-11-30: upload -> index -> ask -> cited answers in one run] |
| 2 | Source code, modular structure | `app/ingestion`, `app/retrieval`, `app/generation`, `app/api`, `evaluation/`, `tests/` | Verified |
| 3 | README with setup and execution | `README.md` | Verified: fresh-venv install from pinned requirements, tests run |
| 4 | Architecture diagram | `docs/ARCHITECTURE.md` (Mermaid, renders on GitHub) | Verified (rendered and inspected) |
| 5 | Sample documents and test queries | `sample_docs/` (4 TXT + 3 PDFs, regenerable via `make_sample_pdfs.py`), `evaluation/queries.json` (17 queries) | Verified |
| 6 | Evaluation report with limits | `docs/EVALUATION_REPORT.md` | Verified, with the stated small-corpus limit |
| 7 | Technical decision document (3+ decisions) | `docs/TECHNICAL_DECISIONS.md` | Verified |
| 8 | Demonstration of the working application | `docs/DEMO.md` + real-provider browser recording | Verified [BROWSER LIVE]: full upload-to-answer flow recorded 2026-11-30 |

## Honest limits

- Retrieval comparison cannot rank dense vs BM25 on a 12-chunk corpus (both score 1.00).
- OCR path is implemented and unit-tested but not exercised on real scanned PDFs.
- The first live browser run showed a real Voyage free-tier rate limit (503, handled
  gracefully); that footage is kept as evidence of error handling.
