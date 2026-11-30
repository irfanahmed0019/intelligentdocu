from pathlib import Path

from app.ingestion.pdf_loader import load_pdf
from app.ingestion.txt_loader import load_txt


def load_document(file_path: str | Path):
    """Pick the right loader from the file extension."""
    # turn the input into a Path object
    path = Path(file_path)
    # lowercase it so .PDF and .pdf both work
    extension = path.suffix.lower()

    if extension == ".pdf":
        # PDFs are read page by page with PyMuPDF
        return load_pdf(path)
    if extension == ".txt":
        # TXT files are read as one page
        return load_txt(path)
    raise ValueError(f"Unsupported file format: {extension}")
