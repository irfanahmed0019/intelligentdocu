
import os

import pytest

from app.retrieval.embedder import Embedder
from app.retrieval.vector_store import VectorStore
from app.retrieval.retriever import Retriever

# Live check: needs a Voyage key and a locally built index in data/index.
pytestmark = pytest.mark.skipif(
    not os.getenv("VOYAGE_API_KEY") or not os.path.isdir("data/index"),
    reason="needs VOYAGE_API_KEY and a built index in data/index",
)


def test_retrieval():

    print("Loading FAISS index...")

    store = VectorStore.load("data/index")
    embedder = Embedder()

    retriever = Retriever(
        embedder=embedder,
        vector_store=store,
    )

    query = "What are the different types of keyboard connectors?"

    print(f"\nQuestion: {query}")

    results = retriever.retrieve(
        query=query,
        top_k=5,
    )

    assert results, "No relevant chunks retrieved"

    for rank, result in enumerate(results, start=1):

        print(f"\n--- RESULT {rank} ---")
        print(f"Source: {result['source']}")
        print(f"Page: {result['page_number']}")
        print(f"Score: {result['score']:.4f}")
        print(f"Text:\n{result['text'][:700]}")
