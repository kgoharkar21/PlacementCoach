"""Public DTOs never include storage references or the server's grading key."""

from datetime import datetime
from typing import Literal, Self
from uuid import UUID

from pydantic import Field, model_validator

from app.schemas.jobs import Classification, Contract

Stage = Literal[
    "queued",
    "analyzing",
    "retrieving",
    "matching",
    "writing",
    "validating",
    "exporting",
    "ready",
    "failed",
]
Section = Literal[
    "Contact",
    "Summary",
    "Skills",
    "Projects",
    "Experience",
    "Education",
    "Certifications",
    "Achievements",
]
Format = Literal["pdf", "docx"]


class Layout(Contract):
    first: Section | None = None
    omit: list[Section] = Field(default_factory=list, max_length=6)

    @model_validator(mode="after")
    def check(self) -> Self:
        if (
            self.first == "Contact"
            or "Contact" in self.omit
            or self.first in self.omit
            or len(set(self.omit)) != len(self.omit)
        ):
            raise ValueError("Invalid section selection")
        return self


class Start(Contract):
    request_id: UUID
    match_id: UUID
    job_id: UUID
    resume_id: UUID
    resume_version_id: UUID
    parent_id: UUID | None = None
    edits: Layout = Field(default_factory=Layout)


class Run(Contract):
    id: UUID
    match_id: UUID
    parent_id: UUID | None
    number: int | None
    stage: Stage
    error_code: str | None
    created_at: datetime
    completed_at: datetime | None


class Source(Contract):
    match_id: UUID
    resume_id: UUID
    resume_version_id: UUID
    filename: str
    version_number: int
    job_id: UUID
    revision: int
    role: str | None
    company: str | None
    created_at: datetime


class Entry(Run):
    source: Source
    edits: Layout


class Claim(Contract):
    key: str
    text: str = Field(min_length=1, max_length=12000)
    label: str
    origin: Literal["confirmed extraction", "confirmed correction", "confirmed profile"]
    pages: list[int] = Field(default_factory=list)
    requirements: list[str] = Field(default_factory=list)
    chunks: list[UUID] = Field(default_factory=list)


class Block(Contract):
    section: Section
    claims: list[Claim] = Field(min_length=1)


class RequirementView(Contract):
    id: str
    text: str
    classification: Classification


class Highlight(Contract):
    lead: str
    keys: list[str]
    text: str


class Content(Contract):
    highlights: list[Highlight]
    blocks: list[Block] = Field(min_length=1)
    changes: list[str]
    requirements: list[RequirementView]
    confirmed_at: datetime
    profile_updated_at: datetime | None
    supported: int = Field(ge=1)
    validation: Literal["verified"]


class Preview(Contract):
    run: Entry
    content: Content
    content_hash: str
    unlocked: bool


class Option(Contract):
    id: UUID
    text: str


class Question(Contract):
    id: UUID
    text: str
    options: list[Option] = Field(min_length=4, max_length=4)


class Quiz(Contract):
    questions: list[Question] = Field(min_length=5, max_length=5)


class Answer(Contract):
    question_id: UUID
    option_id: UUID


class Submit(Contract):
    request_id: UUID
    answers: list[Answer] = Field(min_length=5, max_length=5)


class Attempt(Contract):
    id: UUID
    score: int = Field(ge=0, le=5)
    passed: bool
    created_at: datetime


class Feedback(Contract):
    question_id: UUID
    explanation: str
    reference: str
    correct: bool


class Result(Attempt):
    feedback: list[Feedback]
    unlocked: bool
