from dataclasses import dataclass

@dataclass
class DocumentPage:
    text: str
    source: str
    page_number: int
    file_type: str
    image_count: int=0
    image_path: str | None = None
