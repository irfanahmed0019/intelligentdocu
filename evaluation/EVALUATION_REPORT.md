# Retrieval Evaluation Report

## 1. Objective

Evaluate the retrieval performance of the IntelligentDocu conversational RAG system using representative questions from the indexed document collection.

## 2. Evaluation Setup

- Embedding model: Voyage AI voyage-4-lite
- Vector database: FAISS
- Retrieval strategy: Dense semantic retrieval
- Retrieval depth: Top 5
- Evaluation queries: 10
- Answerable queries: 8
- Unanswerable queries: 2

## 3. Evaluation Metrics

**Hit@5:** Measures whether the expected document and page appear within the top five retrieved results.

**MRR@5:** Measures the reciprocal rank of the first relevant result, averaged across answerable queries.

## 4. Results

| Metric | Result |
|---|---:|
| Total queries | 10 |
| Answerable queries | 8 |
| Unanswerable queries | 2 |
| Successful retrievals | 8/8 |
| Hit@5 | 1.0000 |
| MRR@5 | 1.0000 |

All eight answerable queries retrieved their expected document page at rank 1.

## 5. Unanswerable Queries

Two questions were intentionally designed without supporting information in the indexed documents:

- Who invented the keyboard?
- What is the current price of a computer?

The retriever returned semantically related chunks, but these results do not establish that the requested information is available.

The generation component must therefore evaluate evidence sufficiency and abstain when appropriate.

## 6. Limitations

- The evaluation uses only ten queries.
- Most answerable queries refer to one PDF document.
- Expected source pages were manually labeled.
- The evaluation measures page-level retrieval, not complete answer correctness.
- Results may differ with other document collections and query formulations.

## 7. Future Improvements

- Compare dense retrieval against BM25 keyword retrieval.
- Evaluate answer correctness and citation accuracy.
- Test duplicate and contradictory documents.
- Expand the evaluation dataset.
- Introduce calibrated relevance thresholds and improve abstention behavior.

## 8. Conclusion

The current dense retrieval implementation achieved Hit@5 of 1.0000 and MRR@5 of 1.0000 across eight answerable evaluation queries.

These results demonstrate strong retrieval performance on the selected test set. Further testing is necessary before generalizing the results to larger and more diverse document collections.
