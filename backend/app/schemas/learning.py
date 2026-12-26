from datetime import date, datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import Field, StringConstraints, model_validator

from app.schemas.jobs import Contract, Finding, Importance, Label

Answer = Literal["have", "learn", "unsure"]
Priority = Literal["high", "medium", "low"]
Minutes = Annotated[int, Field(strict=True, ge=1, le=480)]
Description = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=1000, pattern=r"^[^\x00]+$"
    ),
]


class Source(Contract):
    id: UUID
    job_id: UUID
    resume_version_id: UUID
    filename: str
    version_number: int
    role: str | None
    company: str | None
    created_at: datetime


class Clarify(Contract):
    requirement_id: Label
    answer: Answer


class Confirmation(Clarify):
    id: int
    source: str
    created_at: datetime


class Topic(Contract):
    requirement_id: str
    skill: str
    importance: Importance
    confirmed: bool
    priority: Priority = "low"
    score: int = 0
    prerequisites: list[str] = Field(default_factory=list)


class Preferences(Contract):
    goal: Label
    minutes: Annotated[int, Field(strict=True, ge=15, le=480)]
    days: list[Annotated[int, Field(strict=True, ge=0, le=6)]] = Field(
        min_length=1, max_length=7
    )
    start: date
    target: date

    @model_validator(mode="after")
    def valid(self) -> Self:
        if (
            len(set(self.days)) != len(self.days)
            or not 0 <= (self.target - self.start).days < 180
        ):
            raise ValueError("Check weekdays and dates")
        return self


class Generate(Contract):
    request_id: UUID
    job_match_id: UUID
    preferences: Preferences
    clarification_id: int = Field(ge=0, strict=True)
    parent_id: UUID | None = None
    confirm_regeneration: bool = Field(False, strict=True)


class GapReport(Contract):
    source: Source
    goal: str
    findings: list[Finding]
    answers: dict[str, Confirmation]
    clarification_id: int
    topics: list[Topic]
    latest_plan_id: UUID | None
    today: date
    materials: list[str]


class Material(Contract):
    title: Label
    content: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, min_length=40, max_length=6000, pattern=r"^[^\x00]+$"
        ),
    ]
    approved: bool = Field(strict=True)


class Reference(Contract):
    document_id: UUID
    chunk_id: UUID
    title: str
    excerpt: str


class Fields(Contract):
    title: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=600,
            pattern=r"^[^\x00-\x1f]+$",
        ),
    ]
    description: Description
    minutes: Minutes
    due: date


class Details(Fields):
    topic: Topic
    origin: Literal["generated", "edited", "student"]
    objective: Description
    activity: Description
    criteria: Description
    resource_id: UUID | None = None
    resource: Reference | None = None
    resource_type: str


class Task(Contract):
    id: UUID
    details: Details
    status: Literal["not_started", "in_progress", "completed", "dismissed"]
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class Revision(Contract):
    revision: int = Field(strict=True, ge=1)


class Add(Revision):
    related_task_id: UUID
    fields: Fields
    criteria: Description


class Edit(Revision):
    fields: Fields


class Action(Revision):
    action: Literal["start", "complete", "reopen", "dismiss", "up", "down"]


class Progress(Contract):
    total: int
    completed: int
    in_progress: int
    percent: int
    minutes: int
    overdue: int


class Week(Contract):
    number: int
    objective: str
    skills: list[str]
    outcome: str
    tasks: list[Task]
    progress: Progress


class PlanSummary(Revision):
    clarification_id: int
    id: UUID
    job_match_id: UUID
    parent_id: UUID | None
    preferences: Preferences
    status: Literal["draft", "active", "completed", "archived"]
    stage: Literal[
        "queued", "analyzing", "retrieving", "planning", "validating", "ready", "failed"
    ]
    error_code: str | None
    created_at: datetime
    approved_at: datetime | None

    @property
    def title(self) -> str:
        return f"Practice plan for {self.preferences.goal}"


class Roadmap(Contract):
    plan: PlanSummary
    title: str
    source: Source
    progress: Progress
    weeks: list[Week]
    dismissed: list[Task]
    today: date


class Approve(Revision):
    replace: bool = Field(False, strict=True)
