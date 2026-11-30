"""API checks that need no provider keys: the pipeline is replaced by fakes."""
import pytest
from fastapi.testclient import TestClient

import app.api.main as api


class FakeStore:
    def __init__(self):
        self.chunks, self.size = [], 0

    def add(self, embeddings, chunks):
        self.chunks.extend(chunks)
        self.size += len(chunks)

    def save(self, directory):
        pass


class FakeEmbedder:
    def embed_documents(self, texts):
        return [[0.0] * 4 for _ in texts]


class FakePipeline:
    def __init__(self, index_path=None, top_k=5, max_turns=5):
        self.vector_store = FakeStore()
        self.embedder = FakeEmbedder()
        self.fail = None

    def ask(self, question, memory):
        if self.fail:
            raise self.fail
        memory.add_turn(question, "an answer")
        return {
            "answer": "an answer", "answered": True,
            "sources": [{"id": "S1", "source": "a.txt", "page_number": 1}],
            "original_question": question, "retrieval_query": question,
        }


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "RAGPipeline", FakePipeline)
    monkeypatch.setattr(api, "DOCUMENT_DIR", tmp_path / "docs")
    monkeypatch.setattr(api, "INDEX_DIR", tmp_path / "index")
    monkeypatch.setattr(api, "EMBEDDING_DELAY", 0)
    with TestClient(api.app) as c:
        yield c


def upload(client, name, data):
    return client.post("/upload", files=[("files", (name, data))])


def test_health(client):
    body = client.get("/health").json()
    assert body["status"] == "healthy" and body["vectors"] == 0


def test_upload_txt_indexes_and_lists(client):
    r = upload(client, "a.txt", b"some searchable words here")
    assert r.status_code == 200
    assert r.json()["chunks_added"] == 1
    docs = client.get("/documents").json()
    assert docs["total_documents"] == 1
    assert docs["documents"][0]["filename"] == "a.txt"


def test_unsupported_extension_is_400(client):
    assert upload(client, "a.csv", b"x").status_code == 400


def test_empty_file_is_400(client):
    assert upload(client, "a.txt", b"").status_code == 400


def test_fake_pdf_is_400(client):
    assert upload(client, "a.pdf", b"not a pdf at all").status_code == 400


def test_non_utf8_txt_is_400(client):
    assert upload(client, "a.txt", b"\xff\xfe\x00bad").status_code == 400


def test_oversized_file_is_413(client, monkeypatch):
    monkeypatch.setattr(api, "MAX_FILE_SIZE", 10)
    assert upload(client, "a.txt", b"x" * 50).status_code == 413


def test_too_many_files_is_400(client):
    files = [("files", (f"f{i}.txt", b"words")) for i in range(11)]
    assert client.post("/upload", files=files).status_code == 400


def test_same_filename_twice_is_409(client):
    assert upload(client, "a.txt", b"first words").status_code == 200
    assert upload(client, "a.txt", b"other words").status_code == 409


def test_failed_upload_leaves_no_file_behind(client):
    upload(client, "a.pdf", b"not a pdf at all")
    assert not (api.DOCUMENT_DIR / "a.pdf").exists()


def test_ask_returns_answer_and_session(client):
    r = client.post("/ask", json={"question": "What?"})
    body = r.json()
    assert r.status_code == 200
    assert body["answered"] is True and body["session_id"]
    assert body["sources"][0]["source"] == "a.txt"


def test_ask_rejects_empty_question(client):
    assert client.post("/ask", json={"question": ""}).status_code == 422


def test_gemini_unavailable_is_503_with_retry_after(client):
    from app.generation.generator import GeminiServiceUnavailable

    client.app.state.pipeline.fail = GeminiServiceUnavailable("try later")
    r = client.post("/ask", json={"question": "q"})
    assert r.status_code == 503
    assert r.json()["detail"] == "try later"
    assert r.headers["Retry-After"] == "30"


def test_ask_value_error_is_422_and_other_errors_are_502(client):
    client.app.state.pipeline.fail = ValueError("bad")
    assert client.post("/ask", json={"question": "q"}).status_code == 422
    client.app.state.pipeline.fail = RuntimeError("boom")
    assert client.post("/ask", json={"question": "q"}).status_code == 502


def test_session_can_be_cleared_once(client):
    sid = client.post("/ask", json={"question": "q"}).json()["session_id"]
    assert client.delete(f"/session/{sid}").status_code == 200
    assert client.delete(f"/session/{sid}").status_code == 404
