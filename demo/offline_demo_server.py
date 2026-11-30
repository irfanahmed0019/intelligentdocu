"""OFFLINE DEMO server. Uses a hash-based embedder and an extractive MOCK
generator instead of Voyage/Gemini, so it needs no keys and makes no network
calls. Answers shown here are NOT real LLM answers.

Run: python demo/offline_demo_server.py   (serves the API on port 8000)
"""
import hashlib
import os
import re
import sys
from pathlib import Path

import numpy as np
import uvicorn

# the real clients are created and then replaced, so placeholder keys are enough
os.environ.setdefault("VOYAGE_API_KEY", "offline-demo")
os.environ.setdefault("GEMINI_API_KEY", "offline-demo")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app.api.main as api_main
from app.rag_pipeline import RAGPipeline
from app.retrieval.retriever import Retriever

DIM = 1024
STOP = set("the a an of to is are in on for how what does do many much can be and or it its with by at as".split())


def embed(text):
    v = np.zeros(DIM, dtype=np.float32)
    for w in re.findall(r"\w+", text.lower()):
        if w not in STOP:
            v[int(hashlib.md5(w.encode()).hexdigest(), 16) % DIM] += 1
    if not v.any():
        v[0] = 1.0
    return (v / np.linalg.norm(v)).tolist()


class MockEmbedder:
    def embed_documents(self, texts):
        return [embed(t) for t in texts]

    def embed_query(self, q):
        return embed(q)


class MockRewriter:
    def rewrite(self, query, conversation_history=""):
        return query


class MockGenerator:
    TAG = "[OFFLINE DEMO: extractive mock, not a Gemini answer] "

    def generate(self, query, retrieved_chunks):
        words = {w for w in re.findall(r"\w+", query.lower()) if w not in STOP}
        best = None
        for c in retrieved_chunks:
            overlap = words & {w for w in re.findall(r"\w+", c["text"].lower())}
            if len(overlap) >= 2 and (best is None or len(overlap) > best[0]):
                best = (len(overlap), c)
        if best is None:
            return {"answer": self.TAG + "I could not find relevant information in the available documents.",
                    "sources": [], "answered": False}
        c = best[1]
        return {"answer": self.TAG + c["text"][:300] + " [S1]",
                "sources": [{"id": "S1", "source": c["source"], "page_number": c["page_number"]}],
                "answered": True}


class DemoPipeline(RAGPipeline):
    def __init__(self, **kw):
        super().__init__(**kw)
        # swap the real providers for the offline mocks
        self.embedder = MockEmbedder()
        self.retriever = Retriever(embedder=self.embedder, vector_store=self.vector_store)
        self.generator = MockGenerator()
        self.query_rewriter = MockRewriter()


api_main.RAGPipeline = DemoPipeline

if __name__ == "__main__":
    uvicorn.run(api_main.app, host="127.0.0.1", port=8000)
