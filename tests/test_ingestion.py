import pytest

from app.ingestion.build_chunks import build_chunks
from app.ingestion.chunker import chunk_document
from app.ingestion.loader import load_document
from app.ingestion.schemas import DocumentPage

from tests.conftest import SAMPLE_DOCS


def test_pdf_pages_and_text_extracted():
    pages = load_document(SAMPLE_DOCS / "solar_energy_basics.pdf")
    assert [p.page_number for p in pages] == [1, 2, 3]
    assert "photovoltaic" in pages[0].text
    assert all(p.source == "solar_energy_basics.pdf" for p in pages)
    assert all(p.file_type == "pdf" for p in pages)


def test_txt_loaded_as_single_page():
    pages = load_document(SAMPLE_DOCS / "ml_intro.txt")
    assert len(pages) == 1
    assert pages[0].page_number == 1
    assert "Overfitting" in pages[0].text


def test_unsupported_extension_rejected(tmp_path):
    path = tmp_path / "notes.docx"
    path.write_bytes(b"x")
    with pytest.raises(ValueError):
        load_document(path)


def test_chunks_keep_metadata_and_overlap():
    page = DocumentPage(
        text=" ".join(f"w{i}" for i in range(1200)),
        source="long.txt",
        page_number=7,
        file_type="txt",
    )
    chunks = chunk_document(page, chunk_size=500, overlap=100)
    assert len(chunks) == 3
    assert all(c.source == "long.txt" and c.page_number == 7 for c in chunks)
    assert chunks[0].start_word == 0 and chunks[0].end_word == 500
    assert chunks[1].start_word == 400  # 100 word overlap
    assert chunks[-1].end_word == 1200


def test_chunker_rejects_bad_settings():
    page = DocumentPage(text="a b c", source="s", page_number=1, file_type="txt")
    with pytest.raises(ValueError):
        chunk_document(page, chunk_size=0)
    with pytest.raises(ValueError):
        chunk_document(page, chunk_size=10, overlap=10)


def test_empty_page_gives_no_chunks():
    page = DocumentPage(text="   ", source="s", page_number=1, file_type="txt")
    assert chunk_document(page) == []


def test_build_chunks_covers_all_sample_documents():
    chunks = build_chunks(SAMPLE_DOCS)
    sources = {c.source for c in chunks}
    assert {"solar_energy_basics.pdf", "library_rules_2023.txt"} <= sources
