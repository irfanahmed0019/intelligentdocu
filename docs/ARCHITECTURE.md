# IntelligentDocu architecture

## Overview

IntelligentDocu has two main paths:

- **Ingestion:** uploaded files are extracted, chunked, embedded, and indexed.
- **Question answering:** a query is prepared, relevant chunks are retrieved, and Gemini generates a cited response.

## Diagram

![IntelligentDocu RAG architecture](assets/intelligentdocu-architecture.png)

*The BM25 path is shown as an evaluation baseline. It is not combined with FAISS in the live question-answering path.*

## Main components

| Component | Job |
|---|---|
| Streamlit | Uploads documents and displays answers |
| FastAPI | Handles requests and connects the UI to the pipeline |
| PDF/TXT loaders | Read supported files and produce page-level text records |
| Chunker | Creates 500-word chunks with 100-word overlap |
| Voyage AI | Embeds document chunks and search queries |
| FAISS | Stores normalized vectors and performs dense search |
| BM25 | Runs a separate keyword-retrieval comparison |
| Conversation memory | Keeps the latest five turns per session |
| Query rewriter | Uses conversation history to make follow-up queries standalone |
| Gemini | Generates a structured answer from retrieved context |

## Ingestion flow

1. The user selects PDF and TXT files in Streamlit.
2. The frontend sends the files to `POST /upload`.
3. FastAPI validates file count, size, extension, filename, and content.
4. The loaders extract text. PDF page numbers are retained; a TXT file is represented as page 1.
5. The chunker creates overlapping word windows and records source, page, chunk ID, and word offsets.
6. Voyage AI creates embeddings in batches.
7. FAISS stores the normalized vectors. Chunk metadata is stored alongside the index.

The API currently accepts up to 10 files per request and limits each file to 20 MB.

## Question flow

1. The frontend sends a question and optional session ID to `POST /ask`.
2. FastAPI gets or creates the session's conversation memory.
3. The query rewriter uses recent turns to resolve follow-up references. A first question with no history skips rewriting. An empty rewrite, or a failed rewrite call, falls back to the original question.
4. Voyage AI embeds the search query.
5. The FAISS retriever returns up to five chunks.
6. The generator builds a prompt from those chunks and asks Gemini for structured JSON.
7. The generator checks the returned fields and filters source IDs against the sources actually supplied to the model.
8. The API returns the answer, answer status, source references, session ID, original question, and retrieval query.

If there are no retrieved chunks, the generator returns an unanswered response without calling Gemini.

## Retrieval details

The FAISS index uses `IndexFlatIP`. Document and query vectors are L2-normalized before search, so the inner product is cosine similarity. The current index performs exact search rather than approximate nearest-neighbour search.

BM25 is implemented separately and used by the evaluation scripts. It is not a second stage in the live dense retrieval flow.

## Conversation handling

Conversation memory stores up to five question-and-answer turns for each session. The API keeps session memory in process memory. Clearing a session removes that session's history.

## Error handling

| Situation | What the code does |
|---|---|
| Bad upload (type, size, empty, fake PDF, non-UTF-8 TXT, bad filename) | HTTP 400, 413 or 409; partial files are removed |
| No readable text or no chunks | HTTP 422 on upload |
| Empty question or invalid input in the pipeline | HTTP 422 on `/ask` |
| Missing `VOYAGE_API_KEY` or `GEMINI_API_KEY` | `ValueError` when the pipeline starts, so the API does not start |
| Gemini rate limit or 5xx | The generator retries up to 2 more times (waits of 1 s and 3 s), then raises `GeminiServiceUnavailable`; `/ask` returns HTTP 503 with a `Retry-After: 30` header |
| Voyage failure (including rate limits) | The Voyage client retries up to 3 times with a 90 s timeout; if it still fails, upload or ask returns HTTP 502 |
| Query rewrite call fails | Logged; the original question is used |
| Gemini returns empty text, invalid JSON, wrong fields or types | `RuntimeError`, HTTP 502 |
| Gemini cites an ID that was not supplied | The ID is dropped; with no valid ID left, the answer becomes unanswered |
| Retrieval returns no chunks | Unanswered response without calling Gemini |

Gemini retries apply to the answer-generation call only, not to the query rewriter, and are bounded at 3 attempts in total. A permanent Gemini error (for example a 400) is not retried and returns HTTP 502.

## Limits

The current implementation uses fixed word windows, has no dedicated reranker, and has only been evaluated on a small corpus. PDF pages with fewer than 30 characters of text are sent to PyMuPDF's OCR (`get_textpage_ocr`), which needs Tesseract installed on the machine. The Dockerfile does not install it, and OCR has not been validated on real scanned documents. If OCR raises an error it is logged and the page keeps whatever text it had; a page with no text and no images or drawings is skipped. Large-corpus retrieval, concurrency, and latency under load have not been established by the recorded evaluation.
