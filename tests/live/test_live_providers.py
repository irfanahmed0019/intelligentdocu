"""Live provider tests. Skipped unless VOYAGE_API_KEY and GEMINI_API_KEY are set.

They make a handful of real API calls. Run with:  pytest tests/live -v
"""

import os

import pytest

needs_voyage = pytest.mark.skipif(not os.getenv("VOYAGE_API_KEY"), reason="VOYAGE_API_KEY not set")
needs_gemini = pytest.mark.skipif(not os.getenv("GEMINI_API_KEY"), reason="GEMINI_API_KEY not set")


@needs_voyage
def test_voyage_embeddings_have_expected_shape():
    from app.retrieval.embedder import Embedder

    embedder = Embedder()
    vectors = embedder.embed_documents(["Solar panels convert sunlight into electricity."])
    assert len(vectors) == 1 and len(vectors[0]) == 1024
    assert len(embedder.embed_query("What do solar panels do?")) == 1024


@needs_gemini
def test_gemini_answers_from_context_and_abstains_otherwise():
    from app.generation.generator import Generator

    chunk = {"text": "The AT connector has five sockets.", "source": "a.pdf",
             "page_number": 5, "chunk_id": 0, "score": 1.0, "image_path": None}
    generator = Generator()
    answered = generator.generate("How many sockets does the AT connector have?", [chunk])
    assert answered["answered"] is True and answered["sources"][0]["page_number"] == 5
    abstained = generator.generate("Who invented the keyboard?", [chunk])
    assert abstained["answered"] is False and abstained["sources"] == []
