from pathlib import Path
import json

import faiss
import numpy as np

from app.ingestion.chunker import DocumentChunk


class VectorStore:
    """FAISS vector storage with persistent chunk metadata.

    I use a flat inner-product index (IndexFlatIP) and L2-normalize every
    vector, so the inner product is cosine similarity. For a document
    collection of this size an exact flat index is fast enough and gives
    exact results, so there is no need for an approximate index like IVF.

    FAISS only stores the vectors, not the text they came from, so the
    chunk metadata lives in a parallel list and is saved as JSON next to
    the index file.
    """

    def __init__(self, dimension: int = 1024):
        if dimension <= 0:
            raise ValueError("Dimension must be positive")
        self.dimension = dimension
        # the FAISS index, exact inner-product search
        self.index = faiss.IndexFlatIP(dimension)
        # chunk text and metadata, same order as the vectors
        self.chunks: list[DocumentChunk] = []

    def add(self, embeddings: list[list[float]], chunks: list[DocumentChunk]) -> None:
        if len(embeddings) != len(chunks):
            raise ValueError("Embeddings and chunks must match")
        if not embeddings:
            return

        # FAISS needs float32 arrays
        vectors = np.asarray(embeddings, dtype=np.float32)
        if vectors.ndim != 2 or vectors.shape[1] != self.dimension:
            raise ValueError("Invalid embedding dimensions")
        if not np.isfinite(vectors).all():
            raise ValueError("Invalid embedding values")

        # unit length, so inner product equals cosine similarity
        faiss.normalize_L2(vectors)
        # put the vectors into FAISS
        self.index.add(vectors)
        # keep the matching chunks in the same order
        self.chunks.extend(chunks)

    def search(self, query_embedding: list[float], top_k: int = 5) -> list[tuple[DocumentChunk, float]]:
        """Return the (chunk, cosine similarity) pairs closest to the query."""
        if top_k <= 0:
            raise ValueError("top_k must be positive")
        if self.index.ntotal == 0:
            return []

        query = np.asarray([query_embedding], dtype=np.float32)
        if query.shape != (1, self.dimension):
            raise ValueError("Invalid query dimensions")
        if not np.isfinite(query).all():
            raise ValueError("Invalid query values")
        faiss.normalize_L2(query)

        # ask FAISS for the nearest vectors
        scores, indices = self.index.search(query, min(top_k, self.index.ntotal))

        # FAISS returns index -1 for slots it could not fill, skip those.
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            results.append((self.chunks[idx], float(score)))
        return results

    def save(self, directory: str | Path) -> None:
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        # save the vectors to disk
        faiss.write_index(self.index, str(directory / "index.faiss"))

        metadata = [
            {
                "text": chunk.text,
                "source": chunk.source,
                "page_number": chunk.page_number,
                "chunk_id": chunk.chunk_id,
                "file_type": chunk.file_type,
                "image_count": chunk.image_count,
                "image_path": chunk.image_path,
                "start_word": chunk.start_word,
                "end_word": chunk.end_word,
            }
            for chunk in self.chunks
        ]
        metadata_path = directory / "metadata.json"
        # save the chunk text next to the index
        metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, directory: str | Path):
        directory = Path(directory)
        index_path = directory / "index.faiss"
        metadata_path = directory / "metadata.json"
        if not index_path.exists() or not metadata_path.exists():
            raise FileNotFoundError("FAISS index or metadata missing")

        # load the saved vectors
        index = faiss.read_index(str(index_path))
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))

        store = cls(dimension=index.d)
        store.index = index
        store.chunks = [DocumentChunk(**item) for item in metadata]

        # Each vector must have exactly one metadata entry, otherwise
        # citations would point at the wrong chunks.
        if store.index.ntotal != len(store.chunks):
            raise ValueError("FAISS vector count does not match metadata count")
        return store

    @property
    def size(self) -> int:
        return self.index.ntotal
