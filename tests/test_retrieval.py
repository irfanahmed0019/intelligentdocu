import pytest

from app.ingestion.build_chunks import build_chunks
from app.retrieval.bm25_retriever import BM25Retriever
from app.retrieval.retriever import Retriever
from app.retrieval.vector_store import VectorStore

from tests.conftest import DIMENSION, FakeEmbedder, SAMPLE_DOCS


@pytest.fixture(scope="module")
def chunks():
    return build_chunks(SAMPLE_DOCS)


def test_bm25_finds_expected_page(chunks):
    bm25 = BM25Retriever(chunks)
    top = bm25.retrieve("What does an inverter do?", top_k=3)[0]
    assert (top["source"], top["page_number"]) == ("solar_energy_basics.pdf", 2)


def test_bm25_returns_nothing_for_no_match(chunks):
    assert BM25Retriever(chunks).retrieve("zzzqqq xxyyzz", top_k=3) == []


def test_bm25_validates_input(chunks):
    bm25 = BM25Retriever(chunks)
    with pytest.raises(ValueError):
        bm25.retrieve("   ")
    with pytest.raises(ValueError):
        bm25.retrieve("solar", top_k=0)
    with pytest.raises(ValueError):
        BM25Retriever([])


def build_store(chunks):
    embedder = FakeEmbedder()
    store = VectorStore(dimension=DIMENSION)
    store.add(embedder.embed_documents([c.text for c in chunks]), chunks)
    return store, embedder


def test_vector_store_search_and_persistence(tmp_path, chunks):
    store, embedder = build_store(chunks)
    store.save(tmp_path)
    loaded = VectorStore.load(tmp_path)
    assert loaded.size == len(chunks)

    retriever = Retriever(embedder=embedder, vector_store=loaded)
    result = retriever.retrieve("how long is the performance warranty on solar panels", top_k=3)
    assert result[0]["source"] == "solar_energy_basics.pdf"
    assert result[0]["page_number"] == 3


def test_vector_store_rejects_bad_vectors(chunks):
    store = VectorStore(dimension=DIMENSION)
    with pytest.raises(ValueError):
        store.add([[0.1, 0.2]], chunks[:1])  # wrong dimension
    with pytest.raises(ValueError):
        store.add([[0.1] * DIMENSION], chunks[:2])  # count mismatch


def test_missing_index_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        VectorStore.load(tmp_path)


def test_empty_store_search_returns_empty():
    store = VectorStore(dimension=DIMENSION)
    assert store.search([0.1] * DIMENSION) == []
