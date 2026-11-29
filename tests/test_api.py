"""API tests with a stand-in embedder and generator (no network)."""

import os

import pytest
from fastapi.testclient import TestClient

import app.api.main as main
from app.generation.generator import GeminiServiceUnavailable
from app.rag_pipeline import RAGPipeline
from app.retrieval.vector_store import VectorStore

from tests.conftest import FakeEmbedder, SAMPLE_DOCS


class FakeGenerator:
    def __init__(self):
        self.fail = False

    def generate(self, query, retrieved_chunks):
        if self.fail:
            raise GeminiServiceUnavailable("The AI service is temporarily unavailable.")
        if not retrieved_chunks:
            return {"answer": "No info.", "sources": [], "answered": False}
        top = retrieved_chunks[0]
        return {
            "answer": f"From {top['source']}",
            "sources": [{"id": "S1", "source": top["source"], "page_number": top["page_number"]}],
            "answered": True,
        }


class FakeRewriter:
    def rewrite(self, query, conversation_history):
        if conversation_history == "No previous conversation.":
            return query
        return "REWRITTEN " + query


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # data/ folders are created here
    monkeypatch.setattr(main, "EMBEDDING_DELAY", 0)
    generator = FakeGenerator()

    real_init = RAGPipeline.__init__

    def init(self, *args, **kwargs):
        real_init(
            self, *args, embedder=FakeEmbedder(), generator=generator,
            query_rewriter=FakeRewriter(), **kwargs
        )

    monkeypatch.setattr(RAGPipeline, "__init__", init)
    with TestClient(main.app) as test_client:
        test_client.generator = generator
        yield test_client


def upload(client, *names):
    files = [("files", (n, (SAMPLE_DOCS / n).read_bytes(), "application/octet-stream")) for n in names]
    return client.post("/upload", files=files)


def test_starts_with_empty_index_on_fresh_checkout(client):
    body = client.get("/health").json()
    assert body["status"] == "healthy" and body["vectors"] == 0


def test_ask_before_any_upload_abstains(client):
    body = client.post("/ask", json={"question": "anything?"}).json()
    assert body["answered"] is False


def test_multiple_pdf_and_txt_upload_then_list(client):
    r = upload(client, "solar_energy_basics.pdf", "home_composting_guide.pdf", "ml_intro.txt")
    assert r.status_code == 200
    assert r.json()["uploaded_files"] == ["solar_energy_basics.pdf", "home_composting_guide.pdf", "ml_intro.txt"]
    docs = client.get("/documents").json()
    assert docs["total_documents"] == 3
    assert VectorStore.load("data/index").size == r.json()["total_vectors"]


def test_ask_returns_sources_and_keeps_session(client):
    upload(client, "solar_energy_basics.pdf")
    first = client.post("/ask", json={"question": "how often clean solar panels", "session_id": "s1"}).json()
    assert first["sources"][0]["source"] == "solar_energy_basics.pdf"
    second = client.post("/ask", json={"question": "and the warranty?", "session_id": "s1"}).json()
    assert second["retrieval_query"] == "REWRITTEN and the warranty?"


def test_clear_session(client):
    client.post("/ask", json={"question": "hi there", "session_id": "s1"})
    assert client.delete("/session/s1").status_code == 200
    assert client.delete("/session/s1").status_code == 404
    again = client.post("/ask", json={"question": "and more?", "session_id": "s1"}).json()
    assert again["retrieval_query"] == "and more?"  # memory was cleared


def test_gemini_unavailable_returns_503_with_message(client):
    client.generator.fail = True
    r = client.post("/ask", json={"question": "hello"})
    assert r.status_code == 503
    assert "temporarily unavailable" in r.json()["detail"]
    assert r.headers["retry-after"] == "30"


@pytest.mark.parametrize("name,data,status", [
    ("notes.exe", b"abc", 400),
    ("fake.pdf", b"not a pdf", 400),
    ("empty.txt", b"", 400),
    ("bad.txt", b"\xff\xfe\xfa", 400),
])
def test_bad_uploads_rejected_and_not_kept(client, name, data, status):
    r = client.post("/upload", files=[("files", (name, data, "application/octet-stream"))])
    assert r.status_code == status
    assert name not in os.listdir("data/documents")


def test_duplicate_upload_rejected(client):
    assert upload(client, "ml_intro.txt").status_code == 200
    assert upload(client, "ml_intro.txt").status_code == 409


def test_too_many_files_rejected(client):
    files = [("files", (f"f{i}.txt", b"hello", "text/plain")) for i in range(11)]
    assert client.post("/upload", files=files).status_code == 400


def test_oversized_file_rejected_and_removed(client, monkeypatch):
    monkeypatch.setattr(main, "MAX_FILE_SIZE", 1024)
    r = client.post("/upload", files=[("files", ("big.txt", b"a " * 2000, "text/plain"))])
    assert r.status_code == 413
    assert "big.txt" not in os.listdir("data/documents")


def test_blank_question_rejected(client):
    assert client.post("/ask", json={"question": ""}).status_code == 422
    assert client.post("/ask", json={"question": "   "}).status_code == 422


def test_embedding_rate_limit_returns_503(client, monkeypatch):
    import voyageai.error

    def limited(self, query):
        raise voyageai.error.RateLimitError("limit")

    monkeypatch.setattr(FakeEmbedder, "embed_query", limited)
    r = client.post("/ask", json={"question": "hello there"})
    assert r.status_code == 503
    assert "rate limit" in r.json()["detail"]


def test_same_content_different_name_rejected(client):
    body = b"Library rules: books may be borrowed for 14 days."
    r1 = client.post("/upload", files=[("files", ("a.txt", body, "text/plain"))])
    assert r1.status_code == 200
    r2 = client.post("/upload", files=[("files", ("b.txt", body, "text/plain"))])
    assert r2.status_code == 409
    assert "same content as a.txt" in r2.json()["detail"]
    assert "b.txt" not in os.listdir("data/documents")


def test_same_content_twice_in_one_request_rejected(client):
    body = b"Composting turns kitchen scraps into soil."
    files = [("files", ("x.txt", body, "text/plain")), ("files", ("y.txt", body, "text/plain"))]
    assert client.post("/upload", files=files).status_code == 409
