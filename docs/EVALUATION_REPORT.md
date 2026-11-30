# Evaluation Report

## 1. Summary

This report records what was measured on the current project code. The retrieval evaluation ran with real Voyage AI embeddings and a FAISS index built from the sample documents, and the BM25 baseline ran on the same index contents. The answer checks were done manually.

The main limitation is the size of the evaluation set: 10 questions over one small document collection. The results describe this test set only.

## 2. Retrieval evaluation

Setup:

- Embedding model: Voyage AI `voyage-4-lite`
- Vector database: FAISS
- Retrieval depth: top 5
- Evaluation queries: 10 (8 answerable, 2 unanswerable)
- Relevance criterion: expected source file and page, labeled by hand

Results:

| Retriever | Hit@5 | MRR@5 |
|---|---:|---:|
| Dense: Voyage + FAISS | 1.00 | 1.00 |
| BM25 (keyword baseline) | 0.75 | 0.69 |

The dense retriever returned the expected document page at rank 1 for all 8 answerable queries. BM25 found the expected page for 6 of the 8. The queries are phrased differently from the source text, which is the case dense retrieval is expected to handle better. The set is too small to rank the two methods in general.

The unanswerable queries ("Who invented the keyboard?", "What is the current price of a computer?") have no supporting passage in the documents. The retriever still returns semantically related chunks for them, so the generation step has to judge whether the evidence is enough and abstain when it is not.

The full inputs and outputs are in `evaluation/queries.json`, `evaluation/retrieval_results.json`, and `evaluation/bm25_results.json`, with the older standalone report in `evaluation/EVALUATION_REPORT.md`.

## 3. Answer checks

Answers were reviewed manually against the cited pages. This is not an automated accuracy or faithfulness score, and it should not be treated as a statistical estimate. Unsupported-answer prevention relies on prompt rules and citation validation, so it stays a partial area until an automated check exists.

## 4. Tests

The offline suite now has 58 passing tests and 1 skipped test (run locally on Python 3 with `pytest`; CI runs the same command). It covers the chunker, loaders, FAISS store, BM25, conversation memory, the generator's response and citation validation (with a fake Gemini client), and every API route including the failure statuses. The skipped test needs a Voyage key and a built index. Three scripts under `tests/` (`test_generation.py`, `test_query_rewriter.py`, `test_rag_pipeline.py`) are manual end-to-end checks that need real keys and are not collected by pytest. These tests check code behaviour, not answer quality; quality is covered by sections 2 and 3.

## 5. Limitations

- Only 10 queries, over one small document collection.
- Most answerable queries point at one PDF document.
- Expected sources were labeled by hand.
- The evaluation measures page-level retrieval, not full answer correctness.
- Scanned-PDF OCR has not been validated on real scanned documents.
- Large-corpus performance, concurrency, and latency percentiles have not been measured.

## 6. Future improvements

- Expand the evaluation set and add an automated faithfulness or citation-accuracy check.
- Test duplicate and contradictory documents.
- Calibrate a relevance threshold and improve abstention behavior.
