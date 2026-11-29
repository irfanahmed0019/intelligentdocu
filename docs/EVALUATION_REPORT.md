# Evaluation report

Evidence is labelled: LIVE = real Voyage/Gemini calls (2026-11-29, free-tier keys),
OFFLINE = fakes, no network, LOCAL = BM25, no network.

## 1. Retrieval (LIVE dense, LOCAL BM25)
Corpus: 7 neutral files in `sample_docs/`, 12 chunks. 17 queries (15 answerable incl. 2 on
conflicting library rules, 2 unanswerable). top-k 5.

| Retriever | Hit@5 | MRR@5 |
|---|---|---|
| Dense (voyage-4-lite + FAISS) | 1.00 | 1.00 |
| BM25 | 1.00 | 1.00 |

**Limit:** with 12 chunks, top-5 covers 42% of the corpus and queries share vocabulary with
the documents, so this does NOT show one retriever is better. Re-run on a larger corpus before
drawing conclusions. Unanswerable queries still retrieve chunks (top dense score 0.11 and 0.51;
BM25 0.89 and 4.81), so retrieval score alone cannot detect "no answer".
Files: `evaluation/retrieval_results.json`, `evaluation/bm25_results.json`
(dense file is from the live run; regenerate with `python -m evaluation.run_evaluation`).

## 2. Answer quality (LIVE, manual, 6 questions, not a metric)
| Case | Result |
|---|---|
| Fact question (panel cleaning) | correct, cited solar_energy_basics.pdf p3 |
| Follow-up in same session | rewritten to standalone query, correct, cited p3 |
| Unanswerable (1998 football) | abstained, no sources |
| Document containing an injected instruction | answered the real question, ignored the injection |
| Session cleared then follow-up | no rewrite (memory gone), still answered |
| Conflicting 2023 vs 2024 library rules | reported both (21 days per 2024, 14 per 2023), cited both files (needed one retry after a Voyage rate limit) |

Small sample; not a statistically meaningful accuracy figure.

## 3. Error handling
OFFLINE tests: 50 pass, 2 live tests skipped without keys. Gemini 503/429 -> retry then HTTP 503;
Voyage rate limit -> HTTP 503; rewrite failure -> fallback. A real Voyage rate limit occurred
during the live run and originally surfaced as a generic 502; this was fixed and tested.

## 4. Not measured
Large-corpus retrieval accuracy, latency percentiles, scanned/OCR PDFs, concurrency, Gemini
cost/billing tier of the key used.
