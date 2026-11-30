from pathlib import Path

from app.ingestion.schemas import DocumentPage


def load_txt(file_path: str | Path) -> list[DocumentPage]:
    # turn the input into a Path object
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    if path.suffix.lower() != ".txt":
        raise ValueError("File must be a TXT file")

    # utf-8-sig strips a BOM if the file was saved with one.
    text = path.read_text(encoding="utf-8-sig").strip()

    # A TXT file has no pages, so it is stored as a single page 1.
    return [DocumentPage(text=text, source=path.name, page_number=1, file_type="txt")]
