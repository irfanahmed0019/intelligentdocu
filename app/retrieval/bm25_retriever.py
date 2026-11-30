import re

from rank_bm25 import BM25Okapi


class BM25Retriever:
    """Lexical keyword retrieval with BM25Okapi.

    This is the alternative retrieval approach compared against the
    vector search in the evaluation. BM25 ranks by word overlap, so it
    is strong on exact terms but misses paraphrases that embeddings
    catch. It needs no API key, which also makes it a useful fallback.
    """

    def __init__(self, chunks):
        if not chunks:
            raise ValueError("Cannot build BM25 index from empty chunks")

        # split every chunk into lowercase words
        tokenized = [self._tokenize(chunk.text) for chunk in chunks]

        # Chunks with no usable tokens (for example image-only pages)
        # cannot be scored, so they are left out of the index.
        valid = [(chunk, tokens) for chunk, tokens in zip(chunks, tokenized) if tokens]
        if not valid:
            raise ValueError("No searchable text found in chunks")

        self.chunks = [item[0] for item in valid]
        self.tokenized_chunks = [item[1] for item in valid]
        # build the BM25 keyword index
        self.index = BM25Okapi(self.tokenized_chunks)

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        # letters and digits only, punctuation is dropped
        return re.findall(r"\b[a-z0-9]+\b", text.lower())

    def retrieve(self, query: str, top_k: int = 5) -> list[dict]:
        if not query or not query.strip():
            raise ValueError("Query cannot be empty")
        if top_k <= 0:
            raise ValueError("top_k must be positive")

        # same tokenizing as the chunks
        tokens = self._tokenize(query)
        if not tokens:
            return []

        # BM25 score for every chunk
        scores = self.index.get_scores(tokens)
        # best score first
        ranked_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)

        results = []
        for idx in ranked_indices:
            # A score of 0 means no shared words at all, so stop there.
            if scores[idx] <= 0:
                break
            chunk = self.chunks[idx]
            results.append({
                "text": chunk.text,
                "source": chunk.source,
                "page_number": chunk.page_number,
                "chunk_id": chunk.chunk_id,
                "score": float(scores[idx]),
                "image_path": chunk.image_path,
            })
            if len(results) >= top_k:
                break
        return results
