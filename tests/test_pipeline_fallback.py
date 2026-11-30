"""The pipeline should keep answering when the query rewriter fails."""
from app.generation.conversation import ConversationMemory
from app.rag_pipeline import RAGPipeline


class BrokenRewriter:
    def rewrite(self, query, conversation_history):
        raise RuntimeError("gemini down")


class BlankRewriter:
    def rewrite(self, query, conversation_history):
        return "   "


class SpyRetriever:
    def __init__(self):
        self.queries = []

    def retrieve(self, query, top_k=5):
        self.queries.append(query)
        return []


class FakeGenerator:
    def generate(self, query, retrieved_chunks):
        return {"answer": "none", "sources": [], "answered": False}


def make_pipeline(monkeypatch, rewriter):
    monkeypatch.setenv("VOYAGE_API_KEY", "k")
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    p = RAGPipeline(index_path="does-not-exist")
    p.query_rewriter = rewriter
    p.retriever = SpyRetriever()
    p.generator = FakeGenerator()
    return p


def test_failed_rewrite_uses_original_question(monkeypatch):
    p = make_pipeline(monkeypatch, BrokenRewriter())
    out = p.ask("  What about warranty?  ", memory=ConversationMemory())
    assert p.retriever.queries == ["What about warranty?"]
    assert out["retrieval_query"] == "What about warranty?"


def test_blank_rewrite_uses_original_question(monkeypatch):
    p = make_pipeline(monkeypatch, BlankRewriter())
    p.ask("Hello there", memory=ConversationMemory())
    assert p.retriever.queries == ["Hello there"]
