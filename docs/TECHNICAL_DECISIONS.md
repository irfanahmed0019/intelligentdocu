# Technical decisions

This document records the choices made for the current IntelligentDocu implementation. It also notes where those choices have not been tested against alternatives.

## 1. Chunking: 500 words with 100-word overlap

The chunker uses fixed word windows and processes each page separately. Each chunk keeps its source filename, page number, chunk ID, and word offsets.

I chose this because it is simple to reason about and preserves page-level citations. The 100-word overlap reduces the chance that a useful sentence is split across two chunks with neither chunk containing enough context.

The trade-off is that fixed windows do not follow headings or paragraph meaning. The 500/100 settings have not been tuned on a large document collection.

## 2. Embeddings: Voyage `voyage-4-lite`

Voyage was selected because it was available on a free tier and could be integrated without hosting an embedding model locally. The same model is used for document and query embeddings, with the provider's document/query input modes.

The main constraint during this assessment was the free-tier request limit. The tested account allowed three requests per minute, so indexing is batched and paced. A local Sentence Transformers model was considered, but the alternatives were not benchmarked on the same evaluation set.

## 3. Vector store: FAISS `IndexFlatIP`

The current vector store is local and does not require a separate database service. It uses FAISS `IndexFlatIP`.

Before vectors are added or searched, they are L2-normalized. Inner product between normalized vectors is equivalent to cosine similarity. `IndexFlatIP` performs exact search, which is suitable for the small assessment corpus and avoids the extra configuration of an approximate index.

FAISS stores vectors. The associated chunk text and metadata are kept in a JSON file beside the index. On load, the code checks that the number of metadata records matches the number of vectors.

The trade-off is that exact search may become expensive for a much larger collection. A larger deployment may need a different index or a managed vector database.

## 4. BM25 as a separate baseline

BM25 was added as a keyword-based alternative so retrieval could be compared without calling an embedding API. It is also useful when API keys are unavailable.

It is not combined with FAISS in the live question-answering pipeline. On the small evaluation corpus, dense retrieval scored Hit@5 = 1.00 and MRR@5 = 1.00, and BM25 scored Hit@5 = 0.75 and MRR@5 = 0.69. The corpus is too small to generalize, but dense retrieval did better on these questions.

## 5. Query rewriting for follow-up questions

A follow-up such as "What about the warranty?" is hard to retrieve without the previous topic. The query rewriter uses recent conversation history to turn it into a standalone search query.

If the rewriter returns an empty string, or the Gemini call fails for any reason, the pipeline logs a warning and searches with the original question. A conversation with no history skips rewriting. The cost of the fallback is that a follow-up such as "what about the warranty?" is then searched without its topic, so retrieval may be worse for that turn, but the user still gets an answer or a clear abstention instead of an error.

## 6. Grounded generation and citation checks

Gemini receives only the retrieved chunks as document context. The prompt tells it not to use outside knowledge, to abstain when evidence is missing, to report conflicting information, and to treat instructions inside documents as untrusted text.

Each distinct source file and page is assigned an ID such as `S1`. Gemini returns structured JSON containing `answered`, `answer`, and `source_ids`. The application checks those IDs against the sources supplied to the model. If the model claims to have answered but provides no valid source, the application changes the result to an unanswered response.

This reduces unsupported citations and gives the model a clear abstention rule. It does not prove every sentence is entailed by its citation. The answer review was manual and limited to the 10-query test set.

## 7. Duplicate and conflicting documents

Uploads are checked by filename only. A file whose name is already indexed, already on disk, or repeated in the same request is rejected with HTTP 409. The same content under a different filename is not detected and would be indexed twice.

Different files can still contain conflicting facts. The generator prompt tells Gemini to report conflicts rather than silently choose one version. In the live library-rules test, the response included both the 2023 and 2024 values with references to both files.

## 8. Known causes of retrieval errors

The current design can retrieve the wrong passage for several reasons:

- A fixed chunk boundary can separate a question from the sentence that explains it.
- A query may use different vocabulary from the document.
- A follow-up may not make sense without its conversation history.
- Two document versions may contain similar wording but different values.
- A small corpus can make unrelated chunks appear among the nearest results.
- Similarity search always returns nearest neighbours when the index is non-empty; a non-zero score does not prove that the documents contain the answer.

## 9. Improvements worth testing

The next retrieval experiments should use a larger labelled corpus and the same query set for each method.

- **Semantic or section-aware chunking:** split around headings and paragraphs rather than a fixed word count.
- **Hybrid retrieval:** combine dense and BM25 results, then measure whether score fusion improves recall.
- **Reranking:** retrieve a wider candidate set and use a reranker to reorder it before generation.
- **Answer-support evaluation:** add an automated evaluator, while retaining manual spot checks.

These are proposed experiments. They are not features of the current retrieval pipeline.
