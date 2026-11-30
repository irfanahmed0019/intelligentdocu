import pytest

from app.ingestion.chunker import chunk_document
from app.ingestion.schemas import DocumentPage


def make_page(word_count, page=3):
    text = " ".join(f"w{i}" for i in range(word_count))
    return DocumentPage(
        text=text, source="a.txt", page_number=page, file_type="txt"
    )


def test_short_page_gives_one_chunk_with_metadata():
    chunks = chunk_document(make_page(50))
    assert len(chunks) == 1
    assert chunks[0].source == "a.txt"
    assert chunks[0].page_number == 3
    assert (chunks[0].start_word, chunks[0].end_word) == (0, 50)


def test_chunks_overlap_by_requested_words():
    chunks = chunk_document(make_page(1000), chunk_size=500, overlap=100)
    assert [(c.start_word, c.end_word) for c in chunks] == [
        (0, 500),
        (400, 900),
        (800, 1000),
    ]
    first = chunks[0].text.split()
    second = chunks[1].text.split()
    assert first[-100:] == second[:100]


def test_empty_page_gives_no_chunks():
    page = DocumentPage(
        text="   \n ", source="a.txt", page_number=1, file_type="txt"
    )
    assert chunk_document(page) == []


@pytest.mark.parametrize(
    "size,overlap", [(0, 0), (-5, 0), (100, -1), (100, 100), (100, 150)]
)
def test_bad_settings_are_rejected(size, overlap):
    with pytest.raises(ValueError):
        chunk_document(make_page(10), chunk_size=size, overlap=overlap)
