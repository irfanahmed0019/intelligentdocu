from dataclasses import dataclass

from app.ingestion.schemas import DocumentPage


@dataclass
class DocumentChunk:
    text: str
    source: str
    page_number: int
    chunk_id: int
    file_type: str
    image_count: int = 0
    image_path: str | None = None
    # Word positions of this chunk inside its page, kept for traceability.
    start_word: int = 0
    end_word: int = 0


def chunk_document(document: DocumentPage, chunk_size: int = 500, overlap: int = 100) -> list[DocumentChunk]:
    """Split one document page into overlapping word-based chunks.

    Chunking strategy: fixed-size windows of 500 words with a 100-word
    overlap. Fixed windows are simple and predictable, and the overlap
    makes sure a sentence that falls on a chunk boundary still appears
    complete in at least one chunk, so retrieval does not miss it.
    500 words keeps enough context for the LLM to answer from a single
    chunk without making chunks so large that retrieval gets vague.

    Every chunk keeps its source filename, page number and word range so
    answers can cite exactly where the information came from.
    """
    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Overlap must be >= 0 and < chunk size")

    # work on words, not characters, so chunk size is easy to reason about
    words = document.text.split()
    if not words:
        return []

    # chunks we build and return
    chunks = []
    start = 0
    chunk_id = 0
    while start < len(words):
        # the last chunk can be shorter than chunk_size
        end = min(start + chunk_size, len(words))
        chunks.append(DocumentChunk(
            text=" ".join(words[start:end]),
            source=document.source,
            page_number=document.page_number,
            chunk_id=chunk_id,
            file_type=document.file_type,
            image_count=document.image_count,
            image_path=document.image_path,
            start_word=start,
            end_word=end,
        ))
        # next chunk on this page
        chunk_id += 1
        if end == len(words):
            break
        # step back by the overlap so neighbouring chunks share words
        start = end - overlap

    return chunks
