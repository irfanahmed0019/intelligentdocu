import numpy as np
import pytest

from app.ingestion.chunker import DocumentChunk
from app.retrieval.vector_store import VectorStore


def chunk(i, source="a.txt"):
    return DocumentChunk(
        text=f"chunk {i}", source=source, page_number=1,
        chunk_id=i, file_type="txt",
    )


def basis(dim, i, scale=1.0):
    v = [0.0] * dim
    v[i] = scale
    return v


def test_nearest_chunk_is_returned_first():
    store = VectorStore(dimension=4)
    store.add([basis(4, 0), basis(4, 1)], [chunk(0), chunk(1)])
    results = store.search(basis(4, 1), top_k=2)
    assert results[0][0].chunk_id == 1
    assert results[0][1] == pytest.approx(1.0)


def test_scores_ignore_vector_length_because_of_normalisation():
    store = VectorStore(dimension=4)
    store.add([basis(4, 0, 10.0)], [chunk(0)])
    score = store.search(basis(4, 0, 0.5), top_k=1)[0][1]
    assert score == pytest.approx(1.0)


def test_empty_index_returns_nothing():
    assert VectorStore(dimension=4).search(basis(4, 0)) == []


def test_top_k_larger_than_index_is_clamped():
    store = VectorStore(dimension=4)
    store.add([basis(4, 0)], [chunk(0)])
    assert len(store.search(basis(4, 0), top_k=5)) == 1


def test_mismatched_inputs_are_rejected():
    store = VectorStore(dimension=4)
    with pytest.raises(ValueError):
        store.add([basis(4, 0)], [])
    with pytest.raises(ValueError):
        store.add([[1.0, 2.0]], [chunk(0)])
    with pytest.raises(ValueError):
        store.add([[float("nan")] * 4], [chunk(0)])


def test_save_and_load_round_trip(tmp_path):
    store = VectorStore(dimension=4)
    store.add([basis(4, 0), basis(4, 2)], [chunk(0), chunk(1, "b.txt")])
    store.save(tmp_path)
    loaded = VectorStore.load(tmp_path)
    assert loaded.size == 2
    assert loaded.search(basis(4, 2), top_k=1)[0][0].source == "b.txt"


def test_load_fails_when_index_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        VectorStore.load(tmp_path)


def test_load_detects_metadata_mismatch(tmp_path):
    store = VectorStore(dimension=4)
    store.add([basis(4, 0)], [chunk(0)])
    store.save(tmp_path)
    (tmp_path / "metadata.json").write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError):
        VectorStore.load(tmp_path)
