"""Load and chunk every supported document in a folder (no embeddings)."""

from pathlib import Path

from app.ingestion.chunker import DocumentChunk, chunk_document
from app.ingestion.loader import load_document

SUPPORTED_EXTENSIONS = {".pdf", ".txt"}


def build_chunks(
    directory: str | Path,
    chunk_size: int = 500,
    overlap: int = 100,
) -> list[DocumentChunk]:
    """Return chunks for all PDF and TXT files in a directory."""

    directory = Path(directory)

    if not directory.is_dir():
        raise FileNotFoundError(f"Document folder not found: {directory}")

    chunks: list[DocumentChunk] = []

    for path in sorted(directory.iterdir()):
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        for page in load_document(path):
            chunks.extend(
                chunk_document(page, chunk_size=chunk_size, overlap=overlap)
            )

    return chunks
