# Technical decisions

**Chunking.** 500 words with 100 overlap, per page, so each chunk keeps a page number for
citations. Larger chunks dilute meaning; smaller ones lose context. Overlap avoids cutting an
answer in half at a boundary. Not tuned on a large corpus (see evaluation limits).

**Embedding model.** Voyage `voyage-4-lite`: free tier available, strong retrieval quality for
its size, low latency. Trade-off: free tier is 3 requests/min, so ingestion is paced
(batch 5, ~21 s delay). Alternatives considered: local sentence-transformers (no rate limits,
heavier install); not benchmarked here.

**Vector store.** FAISS inner product on normalised vectors, a local file, no server.

**BM25 baseline.** Kept to compare dense against keyword retrieval and to run with no keys.

**Common causes of incorrect retrieval.** Vocabulary mismatch (BM25), chunk boundary splitting
an answer, follow-up questions with no standalone meaning (fixed by query rewriting),
near-duplicate or conflicting versions of a document, and an index that is too small to
discriminate. Unanswerable questions still return nearest chunks, so score alone is not an
abstention signal (measured: dense top score 0.51 on an unanswerable query).

**Reducing hallucination.** Prompt restricts the model to numbered sources, requires [S#]
citations, instructs abstention, treats document text as data (not instructions), and reports
conflicts with both sources. Returned sources come from the retrieved chunks; citation correctness was checked by hand on a small live sample, not exhaustively.

**Answer quality vs retrieval quality.** Hit@5/MRR measure retrieval only. Answer quality was
checked separately by hand on live questions (see EVALUATION_REPORT.md).
