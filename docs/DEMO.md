# Demonstration

## A. Real-provider run (LIVE, 29 Nov 2026, through the API, free-tier keys)
Corpus: the 7 files in `sample_docs/` (12 chunks). Model: gemini-3.5-flash-lite. Embeddings: voyage-4-lite.

| Question | Result |
|---|---|
| How often should solar panels be cleaned? | Correct answer, cited solar_energy_basics.pdf page 3 |
| (same session) follow-up about warranty | Rewritten to a standalone query, answered "25-year" from page 3 |
| Who won the 1998 football world cup? (not in documents) | Abstained, no sources |
| Park opening hours (document contains an injected instruction) | Answered 6 am to 8 pm with source, ignored the injected instruction |
| After DELETE /session, same follow-up | Not rewritten (memory cleared), still answered from page 3 |
| How many days can a book be borrowed? (2023 vs 2024 rules) | Reported both: 21 days (2024 rules) and 14 days (2023 rules), citing both files. First try returned an error caused by a Voyage 3 requests/min limit; the retry succeeded |

Six questions, checked by hand. This is a demonstration, not an accuracy measurement.

## B. Offline demo (MOCK, no keys)
`python demo/offline_demo_server.py` then `streamlit run frontend/app.py`.
Uses a hash-based embedder and an extractive generator. Answers carry the tag
"[OFFLINE DEMO: extractive mock, not a Gemini answer]". A 64 s screen recording of this was made
in real Chrome (upload of 7 files, 5 questions, citations, evaluations page); it shows the UI and
the real backend, not real AI answers. The recording is NOT in the repo (the web upload cannot carry large binaries). A copy sits in the repo owner's Google Drive with owner-only access, so collaborators cannot open it; to see the same run, execute the two commands above.

## C. Run it yourself with real keys
1. `cp .env.example .env` and add keys.
2. `uvicorn app.api.main:app --port 8000` and `streamlit run frontend/app.py`.
3. In "Ask documents" select all files in `sample_docs/` and click "Upload and index" (about 45 s on a free Voyage key).
4. Ask the questions in section A.
