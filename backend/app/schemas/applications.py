from datetime import date, datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import Field, StringConstraints, model_validator

from app.schemas.jobs import Contract, Label, Listing
from app.schemas.learning import Priority, Revision

Status = Literal[
    "Interested",
    "Preparing",
    "Applied",
    "Online Assessment",
    "Interview",
    "Offer",
    "Rejected",
]
Notes = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=4000, pattern=r"^[^\x00]*$"),
]
Action = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, max_length=300, pattern=r"^[^\x00-\x1f]*$"
    ),
]


class RequestKey(Contract):
    request_id: UUID


class Round(Contract):
    name: Label
    scheduled: date | None = None


class Fields(Contract):
    company: Label
    role: Label
    status: Status = "Interested"
    applied_at: date | None = None
    deadline: date | None = None
    job_id: UUID | None = None
    version_id: UUID | None = None
    rounds: list[Round] = Field(default_factory=list, max_length=20)
    notes: Notes = ""
    next_action: Action = ""
    next_date: date | None = None

    @model_validator(mode="after")
    def paired(self) -> Self:
        if self.next_date and not self.next_action:
            raise ValueError("An action is required with a date")
        return self


class Create(Fields, RequestKey):
    pass


class Update(RequestKey, Revision):
    company: Label | None = None
    role: Label | None = None
    status: Status | None = None
    applied_at: date | None = None
    deadline: date | None = None
    rounds: list[Round] | None = Field(None, max_length=20)
    job_id: UUID | None = None
    version_id: UUID | None = None
    notes: Notes | None = None
    next_action: Action | None = None
    next_date: date | None = None


class Record(Fields, Revision):
    id: UUID
    created_at: datetime
    updated_at: datetime


class Milestone(RequestKey):
    note: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, min_length=1, max_length=1000, pattern=r"^[^\x00]+$"
        ),
    ]


class Event(Revision):
    id: UUID
    application_id: UUID
    created_at: datetime
    event_type: str
    details: list[str]


class Filters(Contract):
    q: Label | None = None
    company: Label | None = None
    role: Label | None = None
    applied_at: date | None = None
    status: Status | None = None
    deadline: Literal["upcoming", "overdue"] | None = None
    sort: Literal["recent", "deadline", "company", "applied", "priority"] = "priority"
    page: int = Field(1, ge=1, le=100000)


class Totals(Contract):
    total: int
    active: int
    interviews: int
    offers: int
    rejected: int
    upcoming: int
    overdue: int
    nearest: date | None
    today: date


class Item(Revision):
    id: UUID
    company: Label
    role: Label
    applied_at: date | None
    status: Status
    deadline: date | None
    next_action: Action
    next_date: date | None


class Overview(Listing[Item]):
    summary: Totals


class Suggestion(Revision):
    application_id: UUID
    title: Label
    explanation: Label
    action: Label
    priority: Priority
    relevant_date: date | None
    facts: list[Label] = Field(min_length=1, max_length=5)
    module: Literal["jobs", "interviews", "learning"] | None = None


class Run(Contract):
    id: UUID
    workflow: Literal["career_chat", "application_review"]
    conversation_id: UUID | None
    application_id: UUID | None
    status: Literal["queued", "retrieving", "generating", "completed", "failed"]
    started_at: datetime
    completed_at: datetime | None
    error_code: (
        Literal[
            "interrupted",
            "provider_failed",
            "invalid_output",
            "source_changed",
            "timeout",
            "unavailable",
        ]
        | None
    )


class Review(Contract):
    run: Run
    suggestion: Suggestion | None


class Approval(RequestKey):
    run_id: UUID
    action: Label


class Choice(Contract):
    id: UUID
    label: str
    job_id: UUID | None = None
