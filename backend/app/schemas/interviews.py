"""Owner-facing projections are separate from planning and model contracts."""

from datetime import datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import AwareDatetime, Field, StringConstraints, model_validator

from app.schemas.jobs import Contract

Kind = Literal["technical", "hr", "mixed", "project"]
Category = Literal["technical", "hr", "project"]
Level = Literal["beginner", "intermediate", "advanced"]
Status = Literal[
    "creating", "in_progress", "evaluating", "completed", "failed", "abandoned"
]
Role = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=120, pattern=r"^[^\x00-\x1f]+$"
    ),
]
Focus = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=80, pattern=r"^[^\x00-\x1f]+$"
    ),
]
Score = Annotated[int, Field(ge=0, le=2, strict=True)]
Short = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=360, pattern=r"^[^\x00-\x1f]+$"
    ),
]


class Settings(Contract):
    role: Role
    kind: Kind
    difficulty: Level
    count: int = Field(default=5, ge=5, le=10, strict=True)
    focus: list[Focus] = Field(default_factory=list, max_length=5)
    match_id: UUID | None = None
    profile_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def scope(self) -> Self:
        if self.match_id and self.profile_at:
            raise ValueError("Use only the selected report profile")
        if len({v.casefold() for v in self.focus}) != len(self.focus):
            raise ValueError("Duplicate focus")
        return self


class Start(Settings):
    request_id: UUID


class Run(Settings):
    id: UUID
    run_id: UUID
    rubric: str
    stage: str
    status: Status
    current_index: int
    evaluated: int
    error_code: str | None
    context_note: str | None
    created_at: datetime
    started_at: datetime | None
    answered_at: datetime | None
    completed_at: datetime | None
    score: int | None = Field(ge=0, le=100)


class Question(Contract):
    id: UUID
    text: str = Field(min_length=10, max_length=1100)
    category: Category
    topic: str = Field(min_length=1, max_length=480)
    source: str


class Planned(Question):
    guidance: str
    resource_id: UUID | None = None


class SessionView(Contract):
    run: Run
    question: Question | None


class Submit(Contract):
    request_id: UUID
    question_id: UUID
    body: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=1500,
            pattern=r"^[^\x00-\x08\x0b\x0c\x0e-\x1f]+$",
        ),
    ]


class Transition(Contract):
    run_id: UUID
    action: Literal["retry", "abandon"]


class Rating(Contract):
    scores: list[Score] = Field(min_length=5, max_length=5)
    confidence: Literal["low", "medium"]
    reason: Short
    advice: Short
    example: Short


class Review(Contract):
    question_id: UUID
    answer_id: UUID
    scores: dict[str, Score]
    confidence: Literal["low", "medium"]
    strengths: list[str]
    missing: list[str]
    correction: str
    explanation: str
    improved: str
    practice: str


class Summary(Contract):
    score: int = Field(ge=0, le=100)
    strongest: list[str]
    improve: list[str]
    recurring: list[str]
    observation: str
    topics: dict[str, int]


class Evaluation(Contract):
    summary: Summary
    reviews: list[Review] = Field(min_length=5, max_length=10)


class ReviewedAnswer(Contract):
    question: Question
    body: str
    created_at: datetime
    review: Review
    resource: str | None = None


class Comparison(Contract):
    previous_id: UUID
    previous_score: int
    change: int
    recurring: list[str]
    improved: list[str]


class Suggestion(Contract):
    answer_id: UUID
    topic: str
    instruction: str
    status: Literal["pending", "accepted", "dismissed", "completed", "existing"]
    plan_id: UUID | None = None


class Feedback(Contract):
    run: Run
    summary: Summary
    answers: list[ReviewedAnswer]
    suggestions: list[Suggestion]
    comparison: Comparison | None


class Decision(Contract):
    action: Literal["accept", "dismiss", "complete", "reopen"]


class Practice(Contract):
    answer_id: UUID
    session_id: UUID
    topic: str
    instruction: str
    status: Literal["accepted", "completed"]
    completed_at: datetime | None


class Stats(Contract):
    total: int
    completed: int
    active: int
