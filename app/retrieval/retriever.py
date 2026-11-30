
from app.retrieval.embedder import Embedder
from app.retrieval.vector_store import VectorStore


class Retriever:
    """
    Retrieve relevant document chunks for a user query.
    """

    def __init__(
        self,
        embedder: Embedder,
        vector_store: VectorStore,
    ):
        self.embedder = embedder
        self.vector_store = vector_store

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
    ) -> list[dict]:

        if not query or not query.strip():
            raise ValueError("Query cannot be empty")

        if top_k <= 0:
            raise ValueError("top_k must be positive")

        # Convert user question into an embedding.
        query_embedding = self.embedder.embed_query(query)

        # Search FAISS for similar document chunks.
        search_results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k,
        )

        results = []

        for chunk, score in search_results:

            results.append({
                "text": chunk.text,
                "source": chunk.source,
                "page_number": chunk.page_number,
                "chunk_id": chunk.chunk_id,
                "score": score,
                "image_path": chunk.image_path,
            })

        return results
