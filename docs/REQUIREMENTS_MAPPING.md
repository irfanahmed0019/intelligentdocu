# Assessment requirements mapping

This file maps the IntelligentDocu assessment requirements to the implementation and the evidence recorded for the current project code.

Status meanings:
- **Pass:** the behaviour was run and observed or covered by the stated tests.
- **Partial:** the implementation or experiment exists, but the evidence is not enough to make a strong claim.

## Functional requirements

| Requirement | Implementation | Status and evidence |
|---|---|---|
| Upload multiple PDF and TXT files | `POST /upload`, `frontend/app.py` | Pass. Multiple PDF and TXT upload through the UI |
| Extract and preprocess content | `app/ingestion/` | Pass for text PDFs and TXT. Real scanned-PDF OCR was not validated |
| Chunk documents for retrieval | `app/ingestion/chunker.py` | Pass. 500-word windows, 100-word overlap, page/source metadata |
| Generate embeddings and store vectors | `embedder.py`, `vector_store.py` | Pass. Live Voyage embeddings and FAISS index |
| Retrieve relevant chunks | `retriever.py` | Pass on the 8 answerable evaluation queries; small corpus |
| Generate answers from retrieved context | `generator.py` | Pass. Answers checked manually against the sources |
| Provide source references | `generator.py`, API response, Streamlit UI | Pass. File and page citations were checked manually |
| Maintain follow-up context | `conversation.py`, `query_rewriter.py` | Pass. Live follow-up and cleared-session behaviour tested |
| Identify unanswerable questions | `generator.py` | Pass on the two live unanswerable queries; prompt-based |
| Avoid unsupported answers | Prompt restrictions and citation validation | Partial. Prompt-injection case passed, but no automated faithfulness check and only a small sample was reviewed |

## Technical requirements

| Requirement | Implementation |
|---|---|
| Python backend | FastAPI |
| Embedding model | Voyage `voyage-4-lite` |
| Vector database | FAISS |
| LLM | Google Gemini |
| Modular RAG pipeline | Separate ingestion, retrieval, generation, and API modules |
| Preprocessing and chunking | PDF/TXT loaders and fixed word-window chunker |
| Structured responses | Pydantic API schemas and structured Gemini JSON |
| Exception handling | Input validation, Voyage client retries, bounded Gemini retries, and mapped HTTP errors (503 when Gemini is unavailable) (see `ARCHITECTURE.md`, error handling) |
| API or user interface | FastAPI and Streamlit |

## Reasoning questions

| Assessment question | Where it is covered |
|---|---|
| Why this chunking strategy? | `TECHNICAL_DECISIONS.md`, section 1 |
| Why this embedding model? | `TECHNICAL_DECISIONS.md`, section 2 |
| How is relevance determined? | `TECHNICAL_DECISIONS.md`, section 3 and 8. Top-5 cosine rank, no score cutoff; Gemini judges sufficiency; evaluation labels are by hand |
| What causes incorrect retrieval? | `TECHNICAL_DECISIONS.md`, section 8 |
| How are hallucinations reduced? | `TECHNICAL_DECISIONS.md`, section 6 |
| What alternative retrieval method was compared? | BM25 baseline; `EVALUATION_REPORT.md`, section 2 |
| How are duplicates and conflicts handled? | `TECHNICAL_DECISIONS.md`, section 7 |

The dense-vs-BM25 comparison is indicative only: on the small evaluation corpus, dense retrieval scored Hit@5 1.00 and BM25 scored 0.75, but a corpus this small cannot rank the two methods in general.

## Evaluation requirements

| Requirement | Evidence |
|---|---|
| At least 10 representative queries | 10 queries in `evaluation/queries.json` |
| Retrieval quality | Hit@5 and MRR@5 for dense retrieval and BM25 |
| Answer support | Manual source check of the evaluation answers |
| Unavailable-answer behaviour | Two live abstentions with no sources |
| Three failure or edge cases | Provider rate limit, same-filename upload, cleared session, invalid inputs, and provider errors; the offline tests in `tests/` cover the upload, API, vector store and generator-validation cases |
| Explain retrieval improvements | `TECHNICAL_DECISIONS.md` and `EVALUATION_REPORT.md` |

## Expected deliverables

| Deliverable | Repository location |
|---|---|
| Working RAG application | `app/`, `frontend/` |
| Modular source code | `app/ingestion/`, `app/retrieval/`, `app/generation/`, `app/api/` |
| Setup instructions | `README.md` |
| Architecture diagram | `docs/ARCHITECTURE.md` and its image asset |
| Sample documents and queries | `sample_docs/`, `evaluation/queries.json` |
| Evaluation report | `docs/EVALUATION_REPORT.md` |
| Technical decisions | `docs/TECHNICAL_DECISIONS.md` |
| Demonstration instructions | `docs/DEMO.md`; recorded browser demonstrations are described there |

## Common submission items

| Item | Where |
|---|---|
| Mandatory reasoning challenge | `RELIABILITY_ANALYSIS.md` |
| AI tool disclosure | `AI_DISCLOSURE.md` (partial: the author's own tool list for the original code is not recorded) |
| Testing with failure and edge cases | `tests/` (58 offline tests) |
| Limitations | README and `EVALUATION_REPORT.md`, section 5 |

## Remaining limitations

One area stays partial: unsupported-answer prevention has prompt and citation safeguards, but no automated faithfulness evaluation. Retrieval comparison and improvement claims also need a larger corpus before a winner or measurable gain can be claimed.
