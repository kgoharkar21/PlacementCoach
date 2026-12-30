from datetime import datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import Field, StringConstraints, model_validator

from app.schemas.applications import RequestKey, Run
from app.schemas.jobs import Contract, Listing

Question = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=500,
        pattern=r"^[^\x00-\x08\x0b\x0c\x0e-\x1f]+$",
    ),
]
Kind = Literal[
    "profile",
    "resume",
    "study",
    "job",
    "match",
    "plan",
    "interview",
    "application",
    "event",
    "summary",
]
Scope = Literal["personal", "general", "missing", "conflict"]


class Ask(RequestKey):
    question: Question
    retry_of: UUID | None = None


class Thread(Contract):
    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime


class Citation(Contract):
    kind: Kind
    id: UUID
    label: str = Field(min_length=1, max_length=240)
    document_id: UUID | None = None
    chunk_id: UUID | None = None
    page: int | None = None


class Answer(Contract):
    content: str = Field(min_length=1, max_length=3000)
    scope: Scope
    citations: list[Citation] = Field(max_length=6)

    @model_validator(mode="after")
    def grounded(self) -> Self:
        if bool(self.citations) != (self.scope in ("personal", "conflict")):
            raise ValueError("Invalid grounding")
        return self


class Turn(Contract):
    id: int
    role: Literal["user", "assistant"]
    run_id: UUID
    created_at: datetime
    content: str
    scope: Scope | Literal["question", "unavailable"]
    citations: list[Citation]


class History(Listing[Turn]):
    conversation: Thread
    latest: Run | None


class Selection(Contract):
    line: int = Field(ge=0, strict=True)


class Choice(Contract):
    evidence: list[Annotated[int, Field(strict=True, ge=1)]] = Field(max_length=4)
    conflict: bool = Field(strict=True)


class Guidance(Contract):
    advice: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=10,
            max_length=420,
            pattern=r"^[^\x00-\x1f]+$",
        ),
    ]
