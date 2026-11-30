
from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=4000,
    )

    session_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=128,
    )


class SourceReference(BaseModel):
    id: str
    source: str
    page_number: int


class AskResponse(BaseModel):
    session_id: str
    original_question: str
    retrieval_query: str
    answer: str
    answered: bool
    sources: list[SourceReference]


class UploadResponse(BaseModel):
    message: str
    uploaded_files: list[str]
    chunks_added: int
    total_vectors: int
