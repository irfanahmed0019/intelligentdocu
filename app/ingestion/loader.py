from pathlib import Path

from app.ingestion.pdf_loader import load_pdf
from app.ingestion.txt_loader import load_txt

def load_document(file_path: str | Path):
    path=Path(file_path)
    extention=path.suffix.lower()
    
    if extention == ".pdf":
        return load_pdf(path)
    
    elif extention == ".txt":
        return load_txt(path)

    else:
        raise ValueError(
            f"Unsupported file format : {extention}"
        )
