# Demonstration

## A. Real-provider browser run (LIVE, 30 Nov 2026, free-tier keys)

Full flow in real Chrome against the FastAPI backend, recorded as a screen video
(about 3 minutes): select the 7 files in `sample_docs/`, click "Upload and index"
(indexed in 46 s with real Voyage embeddings), then ask five questions in the chat UI.

| Question | Result on screen |
|---|---|
| How often should solar panels be cleaned? | Correct answer, citation solar_energy_basics.pdf page 3 |
| (same conversation) What about the warranty? | Follow-up rewritten against history; answered "25-year performance warranty", cited page 3 |
| Who won the 1998 football world cup? (not in documents) | Abstained: context does not contain the answer, no sources |
| How many days can a book be borrowed? (2023 vs 2024 rules) | Both editions reported: 21 days (2024) and 14 days (2023), both files cited |
| What are the park opening hours? (document contains an injected instruction) | Answered 6 am to 8 pm with source; the injected instruction was ignored |

The video file is not stored in the repo (web upload cannot carry large binaries); a copy
sits in the repo owner's Google Drive with owner-only access.

## B. All 17 evaluation questions through the API (LIVE, 30 Nov 2026)

Every query in `evaluation/queries.json` was asked with real providers. 15 answerable
questions all answered correctly with the expected file and page; both unanswerable
questions abstained. Question-by-question results and the hand-check are in
`docs/EVALUATION_REPORT.md` section 2.

## C. Rate-limit behaviour, caught on camera (LIVE, 30 Nov 2026)

In the first recording, a question asked within a minute of indexing hit Voyage's
3 requests/minute free-tier limit. The UI showed the API's graceful message
("The embedding service rate limit was reached. Please wait a minute and try again.",
HTTP 503 with `Retry-After`) and later questions succeeded. Kept as evidence of
error handling, not hidden.

## D. Offline demo (MOCK, no keys)

`python demo/offline_demo_server.py` then `streamlit run frontend/app.py`.
Uses a hash-based embedder and an extractive generator. Answers carry the tag
"[OFFLINE DEMO: extractive mock, not a Gemini answer]". Useful to see the UI without
keys; it is not evidence of real AI answers.

## E. Run it yourself with real keys

1. `cp .env.example .env` and add keys.
2. `uvicorn app.api.main:app --port 8000` and `streamlit run frontend/app.py`.
3. In "Ask documents" select all files in `sample_docs/` and click "Upload and index"
   (about 45 s on a free Voyage key).
4. Ask the questions in section A. Wait about a minute after indexing before the first
   question so the free-tier rate limit window clears.
