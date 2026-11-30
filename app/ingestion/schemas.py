from dataclasses import dataclass


@dataclass
class DocumentPage:
    """One page of an uploaded document (a TXT file counts as one page)."""
    text: str
    source: str
    page_number: int
    file_type: str
    image_count: int = 0
    image_path: str | None = None
