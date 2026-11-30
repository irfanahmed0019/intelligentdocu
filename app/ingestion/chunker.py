
from dataclasses import dataclass

from app.ingestion.schemas import DocumentPage


@dataclass
class DocumentChunk:
    text: str
    source: str
    page_number: int
    chunk_id: int
    file_type: str

    # Visual metadata
    image_count: int = 0
    image_path: str | None = None

    # Chunk position within the page
    start_word: int = 0
    end_word: int = 0


def chunk_document(
    document: DocumentPage,
    chunk_size: int = 500,
    overlap: int = 100,
) -> list[DocumentChunk]:
    """
    Split a document page into overlapping word-based chunks.

    Preserves source, page, image and word-position metadata.
    """

    # Validate configuration
    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "Overlap must be >= 0 and < chunk size"
        )

    # Handle empty or whitespace-only documents
    words = document.text.split()

    if not words:
        return []

    chunks = []
    start = 0
    chunk_id = 0

    while start < len(words):

        end = min(start + chunk_size, len(words))

        chunk_text = " ".join(words[start:end])

        chunks.append(
            DocumentChunk(
                text=chunk_text,
                source=document.source,
                page_number=document.page_number,
                chunk_id=chunk_id,
                file_type=document.file_type,

                # Preserve visual information
                image_count=document.image_count,
                image_path=document.image_path,

                # Preserve original word positions
                start_word=start,
                end_word=end,
            )
        )

        chunk_id += 1

        if end == len(words):
            break

        start = end - overlap

    return chunks
