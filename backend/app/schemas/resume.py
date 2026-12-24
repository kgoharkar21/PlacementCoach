"""Structured evidence and explicit public projections for source resumes."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

Short = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=300, pattern=r"^[^\x00]+$"
    ),
]
Paragraph = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=12000, pattern=r"^[^\x00]+$"
    ),
]
Items = Annotated[list[Short], Field(max_length=150)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Education(Strict):
    institution: Short | None = None
    degree: Short | None = None
    branch: Short | None = None
    start_date: Short | None = None
    end_date: Short | None = None
    grade: Short | None = None


class Experience(Strict):
    organization: Short | None = None
    role: Short | None = None
    start_date: Short | None = None
    end_date: Short | None = None
    responsibilities: Paragraph | None = None
    achievements: Paragraph | None = None


class Project(Strict):
    title: Short | None = None
    description: Paragraph | None = None
    technologies: Short | None = None
    contributions: Paragraph | None = None
    achievements: Paragraph | None = None


class Certification(Strict):
    name: Short | None = None
    issuer: Short | None = None
    date: Short | None = None


class ResumeData(Strict):
    full_name: Short | None = None
    email: EmailStr | None = None
    phone: Short | None = None
    location: Short | None = None
    professional_links: Items = Field(default_factory=list)
    summary: Paragraph | None = None
    technical_skills: Items = Field(default_factory=list)
    programming_languages: Items = Field(default_factory=list)
    frameworks_tools: Items = Field(default_factory=list)
    other_skills: Items = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list, max_length=40)
    experience: list[Experience] = Field(default_factory=list, max_length=40)
    projects: list[Project] = Field(default_factory=list, max_length=60)
    certifications: list[Certification] = Field(default_factory=list, max_length=80)
    achievements: Items = Field(default_factory=list)

    @field_validator("phone")
    @classmethod
    def phone_number(cls, value: str | None) -> str | None:
        if value and (
            not 7 <= sum(c.isdigit() for c in value) <= 15
            or any(c not in "0123456789 +-()." for c in value)
        ):
            raise ValueError("Invalid phone")
        return value

    @model_validator(mode="after")
    def meaningful_rows(self) -> "ResumeData":
        for group in (
            self.education,
            self.experience,
            self.projects,
            self.certifications,
        ):
            if any(not any(row.model_dump().values()) for row in group):
                raise ValueError("Empty record")
        return self


class Review(Strict):
    data: ResumeData
    confirm: bool = Field(strict=True)


class PageText(Strict):
    page: int
    text: str
    normalized: str


class Extraction(Strict):
    parser: str
    page_count: int
    character_count: int
    insufficient_text: bool
    evidence: dict[str, list[int]]


class Version(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    resume_id: UUID
    number: int
    filename: str
    size_bytes: int
    content_type: str
    status: Literal["ready", "needs_review", "failed"]
    uploaded_at: datetime
    corrected_at: datetime | None
    confirmed_at: datetime | None
    deleted_at: datetime | None


class Detail(Version):
    pages: list[PageText]
    extraction: Extraction
    parsed: ResumeData
    corrections: ResumeData | None


class ResumeSummary(BaseModel):
    id: UUID
    created_at: datetime
    deleted_at: datetime | None
    version_count: int
    latest: Version


class UploadLimits(BaseModel):
    max_bytes: int
    max_pages: int


class Library(BaseModel):
    items: list[ResumeSummary]
    page: int
    page_size: int
    total: int
