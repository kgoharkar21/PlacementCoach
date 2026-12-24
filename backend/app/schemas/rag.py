from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Search(Input):
    query: Annotated[
        str, StringConstraints(min_length=1, max_length=500, pattern=r"^[^\x00]+$")
    ]
    source_type: Literal["resume"] = "resume"
    document_ids: list[UUID] | None = Field(default=None, min_length=1, max_length=25)
    source_id: UUID | None = None
    source_version: int | None = Field(default=None, ge=1, le=2147483647)
    section: str | None = Field(
        default=None, min_length=1, max_length=100, pattern=r"^[^\x00]+$"
    )
    page_number: int | None = Field(default=None, ge=1, le=100)
    top_k: int | None = Field(default=None, ge=1, le=20)
    min_score: float | None = Field(default=None, ge=0, le=1)


class Status(BaseModel):
    document_id: UUID
    source_version_id: UUID
    status: Literal[
        "blocked", "pending", "indexing", "indexed", "failed", "reindex_required"
    ]
    error_code: str | None
    chunk_count: int
    embedding_model: str
    dimensions: int
    indexed_at: datetime | None


class Batch(BaseModel):
    items: list[Status]
    next_cursor: UUID | None


class Citation(BaseModel):
    chunk_id: UUID
    document_id: UUID
    source_type: str
    source_id: UUID
    source_version_id: UUID
    source_version: int
    page_number: int | None
    section: str | None
    start_offset: int
    end_offset: int


class SourceChunk(Citation):
    text: str
    chunk_index: int
    content_hash: str


class Hit(SourceChunk):
    score: float


class Results(BaseModel):
    hits: list[Hit]
    insufficient_evidence: bool
    metric: str


class Answer(BaseModel):
    answer: str
    insufficient_evidence: bool
    citations: list[Citation]
