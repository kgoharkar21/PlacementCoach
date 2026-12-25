from datetime import datetime
from typing import Annotated, Literal, Self
from uuid import UUID, uuid4

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.schemas.rag import Citation

Label = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=180, pattern=r"^[^\x00-\x1f]+$"
    ),
]
Category = Literal[
    "skill",
    "technical",
    "tool",
    "responsibility",
    "education",
    "experience",
    "certification",
]
Importance = Literal["required", "preferred", "unspecified"]
Classification = Literal["matched", "partial", "unverified", "missing"]
Stage = Literal[
    "queued",
    "analyzing",
    "retrieving",
    "matching",
    "validating",
    "completed",
    "needs_review",
    "failed",
]


class Contract(BaseModel):
    model_config = ConfigDict(
        extra="forbid", from_attributes=True, hide_input_in_errors=True
    )


class JobInput(Contract):
    description_text: str = Field(min_length=1, max_length=12000, pattern=r"^[^\x00]+$")
    company: Label | None = None
    role: Label | None = None
    location: Label | None = None
    source_url: str | None = Field(
        None, max_length=2048, pattern=r"^https?://[^\s\x00]+$"
    )

    @field_validator("source_url")
    @classmethod
    def metadata_only(cls, value: str | None) -> str | None:
        if value:
            url = HttpUrl(value)
            if url.username or url.password or "\\" in value:
                raise ValueError("Invalid URL")
        return value

    @field_validator("description_text")
    @classmethod
    def meaningful(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Empty description")
        return value


class CreateJob(JobInput):
    request_id: UUID = Field(default_factory=uuid4)


class EditJob(JobInput):
    revision: int = Field(ge=1, strict=True)


class Job(EditJob):
    id: UUID
    created_at: datetime
    updated_at: datetime


class Analysis(Contract):
    resume_id: UUID
    resume_version_id: UUID
    request_id: UUID
    revision: int = Field(ge=1, strict=True)
    confirmed_profile_at: AwareDatetime | None = None


class Gap(Contract):
    request_id: UUID
    requirement_id: str = Field(pattern=r"^R[0-9]{1,2}$")
    confirm: bool = Field(strict=True)

    @field_validator("confirm")
    @classmethod
    def explicit(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Confirmation required")
        return value


class Requirement(Contract):
    id: str
    text: str = Field(min_length=1, max_length=480)
    category: Category
    importance: Importance
    source: str
    normalized: str = Field(min_length=1)
    review: Literal["explicit", "check interpretation"]


class Extraction(Contract):
    role: str | None
    company: str | None
    summary: str
    requirements: list[Requirement] = Field(min_length=1, max_length=48)
    keywords: list[str]


class Fact(Contract):
    key: str
    text: str
    section: str
    origin: Literal["confirmed extraction", "confirmed correction", "confirmed profile"]
    entry: str | None = None


class Snapshot(Contract):
    confirmed_at: datetime
    profile_updated_at: datetime | None
    entries: list[Fact]


class Evidence(Fact):
    citation: Citation | None = None


class Finding(Contract):
    requirement: Requirement
    classification: Classification
    explanation: str
    evidence: list[Evidence]
    recommendation: str
    clarification_required: bool
    confirmed_missing_at: datetime | None = None

    @model_validator(mode="after")
    def support(self) -> Self:
        if self.classification in ("matched", "partial") and not self.evidence:
            raise ValueError("Evidence required")
        if (self.classification == "missing") != bool(self.confirmed_missing_at):
            raise ValueError("Missing requires explicit confirmation")
        return self


class Report(Contract):
    overview: Extraction
    findings: list[Finding]

    @model_validator(mode="after")
    def complete(self) -> Self:
        expected = self.overview.requirements
        if [f.requirement for f in self.findings] != expected or len(
            {r.id for r in expected}
        ) != len(expected):
            raise ValueError("Incomplete results")
        return self


class Run(Contract):
    id: UUID
    job_id: UUID
    revision: int
    resume_id: UUID
    resume_version_id: UUID
    version_number: int
    filename: str
    status: Stage
    error_code: str | None
    created_at: datetime
    completed_at: datetime | None
    analysis_version: str


class Detail(Run):
    jd_snapshot: Job
    review_fields: dict[str, list[str]]
    result: Report | None
    profile_updated_at: datetime | None
    confirmed_at: datetime


class Summary(Contract):
    id: UUID
    role: str | None
    company: str | None
    location: str | None
    revision: int
    created_at: datetime
    latest: Run | None = None


class Listing[T](Contract):
    items: list[T]
    more: bool
