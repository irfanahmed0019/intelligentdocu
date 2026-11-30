import pymupdf
import pytest

from app.ingestion.loader import load_document
from app.ingestion.txt_loader import load_txt


def test_txt_loads_as_single_page(tmp_path):
    f = tmp_path / "note.txt"
    f.write_text("hello world", encoding="utf-8")
    pages = load_txt(f)
    assert len(pages) == 1
    assert pages[0].page_number == 1
    assert pages[0].source == "note.txt"
    assert pages[0].file_type == "txt"


def test_txt_with_bom_is_read_cleanly(tmp_path):
    f = tmp_path / "bom.txt"
    f.write_bytes(b"\xef\xbb\xbfhello")
    assert load_txt(f)[0].text == "hello"


def test_unsupported_extension_is_rejected(tmp_path):
    f = tmp_path / "data.csv"
    f.write_text("a,b")
    with pytest.raises(ValueError):
        load_document(f)


def test_missing_file_is_reported(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_document(tmp_path / "nope.txt")


def test_pdf_keeps_page_numbers(tmp_path):
    f = tmp_path / "two.pdf"
    doc = pymupdf.open()
    for text in ("First page has enough plain text to skip any OCR step.",
                 "Second page also has enough plain text to skip OCR."):
        page = doc.new_page()
        page.insert_text((72, 72), text)
    doc.save(f)
    doc.close()
    pages = load_document(f)
    assert [p.page_number for p in pages] == [1, 2]
    assert "First page" in pages[0].text
    assert pages[1].source == "two.pdf"


def test_corrupt_pdf_gives_value_error(tmp_path):
    f = tmp_path / "bad.pdf"
    f.write_bytes(b"%PDF-1.4 this is not a real pdf")
    with pytest.raises(ValueError):
        load_document(f)
