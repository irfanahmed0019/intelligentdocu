from app.retrieval.embedder import Embedder
from app.retrieval.vector_store import VectorStore


class Retriever:
    """Embed the user's query and find the closest chunks in FAISS."""

    def __init__(self, embedder: Embedder, vector_store: VectorStore):
        # Voyage embedder, turns text into vectors
        self.embedder = embedder
        # FAISS store that holds the chunk vectors
        self.vector_store = vector_store

    def retrieve(self, query: str, top_k: int = 5) -> list[dict]:
        if not query or not query.strip():
            raise ValueError("Query cannot be empty")
        if top_k <= 0:
            raise ValueError("top_k must be positive")

        # embed the question with the same model as the chunks
        query_embedding = self.embedder.embed_query(query)
        # FAISS finds the closest chunks
        search_results = self.vector_store.search(query_embedding=query_embedding, top_k=top_k)

        # plain dicts so the generator does not need the chunk class
        return [
            {
                "text": chunk.text,
                "source": chunk.source,
                "page_number": chunk.page_number,
                "chunk_id": chunk.chunk_id,
                "score": score,
                "image_path": chunk.image_path,
            }
            for chunk, score in search_results
        ]
