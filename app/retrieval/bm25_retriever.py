
import re
from rank_bm25 import BM25Okapi


class BM25Retriever:
    """Lexical retrieval using the BM25Okapi ranking algorithm."""

    def __init__(self, chunks):
        if not chunks:
            raise ValueError("Cannot build BM25 index from empty chunks")

        self.chunks = chunks

        self.tokenized_chunks = [
            self._tokenize(chunk.text)
            for chunk in chunks
        ]

        valid = [
            (chunk, tokens)
            for chunk, tokens in zip(chunks, self.tokenized_chunks)
            if tokens
        ]

        if not valid:
            raise ValueError("No searchable text found in chunks")

        self.chunks = [item[0] for item in valid]
        self.tokenized_chunks = [item[1] for item in valid]

        self.index = BM25Okapi(self.tokenized_chunks)

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        return re.findall(r"\b[a-z0-9]+\b", text.lower())

    def retrieve(self, query: str, top_k: int = 5) -> list[dict]:
        if not query or not query.strip():
            raise ValueError("Query cannot be empty")

        if top_k <= 0:
            raise ValueError("top_k must be positive")

        tokens = self._tokenize(query)

        if not tokens:
            return []

        scores = self.index.get_scores(tokens)

        ranked_indices = sorted(
            range(len(scores)),
            key=lambda i: scores[i],
            reverse=True,
        )

        results = []

        for idx in ranked_indices:
            score = float(scores[idx])

            # Ignore chunks with no lexical match.
            if score <= 0:
                continue

            chunk = self.chunks[idx]

            results.append({
                "text": chunk.text,
                "source": chunk.source,
                "page_number": chunk.page_number,
                "chunk_id": chunk.chunk_id,
                "score": score,
                "image_path": chunk.image_path,
            })

            if len(results) >= top_k:
                break

        return results
