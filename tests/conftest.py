"""Shared offline test helpers. No test here calls Voyage or Gemini."""

import hashlib
import json
import re
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
SAMPLE_DOCS = ROOT / "sample_docs"
DIMENSION = 1024


def hash_embedding(text: str) -> list[float]:
    """Deterministic bag-of-words vector: similar words give similar vectors."""
    vector = np.zeros(DIMENSION, dtype=np.float32)
    for word in re.findall(r"\w+", text.lower()):
        vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % DIMENSION] += 1
    if not vector.any():
        vector[0] = 1.0
    return vector.tolist()


class FakeEmbedder:
    def embed_documents(self, texts):
        return [hash_embedding(t) for t in texts]

    def embed_query(self, query):
        return hash_embedding(query)


class FakeGeminiClient:
    """Stands in for google-genai's client. Scripted replies or errors."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = 0
        self.models = SimpleNamespace(generate_content=self._generate)

    def _generate(self, **kwargs):
        self.calls += 1
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        if isinstance(reply, dict):
            reply = json.dumps(reply)
        return SimpleNamespace(text=reply)


@pytest.fixture
def fake_embedder():
    return FakeEmbedder()


def make_chunk(text, source="doc.pdf", page=1, chunk_id=0):
    return {
        "text": text,
        "source": source,
        "page_number": page,
        "chunk_id": chunk_id,
        "score": 1.0,
        "image_path": None,
    }
