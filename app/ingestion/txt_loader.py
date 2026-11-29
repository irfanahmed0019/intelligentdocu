from pathlib import Path

from app.ingestion.schemas import DocumentPage

def load_txt(file_path: str | Path) -> list[DocumentPage]:
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found : {path}")

    if path.suffix.lower() != ".txt":
        raise ValueError("File must be TXT file ")

    text = path.read_text(encoding="utf-8-sig").strip()

    return [
        DocumentPage(
            text=text,
            source=path.name,
            page_number=1,
            file_type="txt"
        )
    ]
