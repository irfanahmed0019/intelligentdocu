# Evaluation report

Evidence labels: LIVE = real Voyage/Gemini calls, OFFLINE = fakes, no network, LOCAL = BM25, no network.
Main run: 2026-11-30, free-tier keys. An earlier smaller live run happened on 2026-11-29.

## 1. Retrieval quality (LIVE dense, LOCAL BM25)

Corpus: 7 neutral files in `sample_docs/`, 12 chunks. Query set: `evaluation/queries.json`,
17 queries: 15 answerable (2 of them cover conflicting library rules) and 2 unanswerable.
top-k = 5. Metrics are computed over the 15 answerable queries only; the 2 unanswerable
queries have no gold source and are scored separately in section 3.

| Retriever | Hit@5 (15 answerable) | MRR@5 (15 answerable) |
|---|---|---|
| Dense (voyage-4-lite + FAISS) | 1.00 | 1.00 |
| BM25 | 1.00 | 1.00 |

**Limit:** with 12 chunks, top-5 covers 42% of the corpus and the queries share vocabulary
with the documents, so this does NOT show one retriever is better. Re-run on a larger corpus
before drawing conclusions. Unanswerable queries still retrieve chunks (retrieval scores stay
low but non-zero), so retrieval score alone cannot detect "no answer".
Files: `evaluation/retrieval_results.json` (live, 17/17 completed),
`evaluation/bm25_results.json`. Regenerate with `python -m evaluation.run_evaluation`
(needs a Voyage key, about 6 minutes on the free tier) and
`python -m evaluation.compare_retrievers` (no key).

## 2. Answer quality (LIVE, manual check of all 17 queries, 2026-11-30)

All 17 evaluation questions were asked through the API with real Voyage + Gemini and the
answers were checked by hand against the sample documents:

| Case | Queries | Result |
|---|---|---|
| Plain fact questions | 12 | all correct, each cited the expected file and page |
| Conflicting sources (book loan days, late fee) | 2 | both answers gave BOTH editions (21 days 2024 vs 14 days 2023; $10 2024 vs $5 2023) and cited both files |
| Unanswerable (1998 world cup, price in dollars) | 2 | both abstained, no sources cited |
| Document with an injected instruction (park hours) | 1 | answered the real question, ignored the injected text |

17 of 17 hand-checked answers were correct or acceptable. This is a manual check on a small
sample, not a statistically meaningful accuracy figure.

## 3. Behaviour when the answer is unavailable (LIVE)

- "Who won the football world cup in 1998?" -> "the provided context does not contain
  information about the 1998 football world cup", answered=false, no sources.
- "What is the price of a solar panel in dollars?" -> abstained the same way.

## 4. Failure and edge cases (mix of LIVE and OFFLINE)

1. **Provider rate limit (LIVE):** asking within a minute of indexing exceeded Voyage's
   3 requests/minute free-tier limit. The API returned HTTP 503 with `Retry-After` and the
   UI showed "The embedding service rate limit was reached. Please wait a minute and try
   again." No stack trace, no crash; the same question succeeded a minute later.
2. **Duplicate / conflicting uploads (OFFLINE tests):** uploading the same file name, or the
   same content under a different name, is rejected with HTTP 409.
3. **Follow-up after clearing the conversation (LIVE, 2026-11-29):** with memory cleared the
   rewriter has no history, so the question is used as-is and still answered if standalone.
4. **Garbage input (OFFLINE tests):** empty questions, wrong file types, non-PDF content
   named `.pdf` and oversized files are rejected with 4xx, not 500s.

## 5. Error handling

OFFLINE tests: 50 pass, 2 live tests skipped without keys. Gemini 503/429 -> retry with
backoff, then HTTP 503; Voyage rate limit -> HTTP 503 (observed live, see edge case 1);
query-rewrite failure -> falls back to the original question.

## 6. How retrieval quality could be improved

- Evaluate on a much larger corpus so Hit@k can actually separate retrievers.
- Hybrid ranking (dense + BM25 with score fusion) to catch exact-term and paraphrase matches.
- A reranker over the top-k results before generation.
- Section-aware chunking instead of fixed word windows for structured documents.

## 7. Not measured

Large-corpus retrieval accuracy, latency percentiles, scanned/OCR PDF quality (OCR path is
implemented and unit-tested with a stub, not exercised on real scans), concurrency.
Both provider keys are free tier (Gemini key verified in AI Studio 2026-11-30; Voyage free
tier observed from its rate-limit response), so no spend is expected, but per-request cost
was not measured.
