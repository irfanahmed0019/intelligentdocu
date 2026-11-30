# Retrieval Method Comparison

## Objective

Compare dense semantic retrieval using FAISS against lexical retrieval using BM25 on the same document collection and evaluation queries.

## Experimental Setup

- Evaluation queries: 10
- Answerable queries: 8
- Unanswerable queries: 2
- Retrieval depth: Top 5
- Document collection: Indexed PDF and TXT documents
- Relevance criterion: Expected source filename and page number

## Results

| Metric | FAISS | BM25 |
|---|---:|---:|
| Hit@5 | 1.0000 | 0.7500 |
| MRR@5 | 1.0000 | 0.6875 |

## Analysis

FAISS achieved a Hit@5 of 1.0000 and MRR@5 of 1.0000, retrieving relevant evidence at rank 1 for all eight answerable queries.

BM25 achieved a Hit@5 of 0.7500 and MRR@5 of 0.6875. It successfully retrieved relevant evidence for six of the eight answerable queries.

The results suggest that dense semantic retrieval performs better than lexical retrieval on this particular evaluation dataset, especially for questions expressed using different wording from the source documents.

## Limitations

1. The evaluation contains only ten queries.
2. Relevance is judged using source filename and page number.
3. Only one document collection was evaluated.
4. The results do not establish general performance on unseen documents.
5. Retrieval evaluation does not independently establish answer correctness or faithfulness.

## Conclusion

FAISS is selected as the primary retrieval method based on its stronger performance in this experiment. BM25 is retained as an alternative retrieval baseline and may provide complementary lexical matching capabilities.

Further evaluation using larger and more diverse datasets is required before making broader performance claims.
