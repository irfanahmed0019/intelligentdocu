import logging
import os

import voyageai
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# read VOYAGE_API_KEY from a local .env file if there is one
load_dotenv()


class Embedder:
    """Generate document and query embeddings with Voyage AI.

    I picked Voyage because its retrieval-focused models rank well on
    standard benchmarks and the free tier is enough for a project this
    size. Queries are cached so asking the same question twice does not
    spend another free-tier request.
    """

    def __init__(self, model: str = "voyage-4-lite", max_retries: int = 3, timeout: int = 90, client=None):
        if client is None:
            # the key comes from the environment, never from code
            api_key = os.getenv("VOYAGE_API_KEY")
            if not api_key:
                raise ValueError("VOYAGE_API_KEY not found. Check your .env file.")
            client = voyageai.Client(api_key=api_key, max_retries=max_retries, timeout=timeout)

        self.client = client
        self.model = model
        # remembers vectors of questions already asked
        self._query_cache: dict[str, list[float]] = {}
        logger.info("Voyage embedder initialized | Model: %s", self.model)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        # Voyage rejects empty strings, so fail early
        if any(not text.strip() for text in texts):
            raise ValueError("Document texts cannot contain empty strings.")

        # input_type="document" tells Voyage these are passages to be
        # searched, which uses a slightly different representation than queries.
        result = self.client.embed(texts=texts, model=self.model, input_type="document")
        logger.info("Generated embeddings for %d document chunks", len(texts))
        return result.embeddings

    def has_cached_query(self, query: str) -> bool:
        return query in self._query_cache

    def prefetch_queries(self, queries: list[str]) -> None:
        """Embed many queries in ONE request (saves free-tier requests)."""
        # drop duplicates and cached queries
        pending = [q for q in dict.fromkeys(queries) if q not in self._query_cache]
        if not pending:
            return
        result = self.client.embed(texts=pending, model=self.model, input_type="query")
        # store each new vector in the cache
        for query, vector in zip(pending, result.embeddings):
            self._query_cache[query] = vector

    def embed_query(self, query: str) -> list[float]:
        if not query or not query.strip():
            raise ValueError("Query cannot be empty")
        if query in self._query_cache:
            # cache hit, no API call needed
            return self._query_cache[query]
        result = self.client.embed(texts=[query], model=self.model, input_type="query")
        return result.embeddings[0]
