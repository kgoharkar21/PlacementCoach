from datetime import date, datetime
from typing import TYPE_CHECKING, Literal
from uuid import UUID, uuid4

from fastapi_users_db_sqlalchemy import SQLAlchemyBaseUserTableUUID
from fastapi_users_db_sqlalchemy.access_token import SQLAlchemyBaseAccessTokenTable
from pgvector.sqlalchemy import VECTOR
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Metadata registry for future Alembic migrations."""


class User(SQLAlchemyBaseUserTableUUID, Base):
    __tablename__ = "auth_users"
    __table_args__ = (CheckConstraint("email = lower(email)", name="canonical_email"),)
    last_login: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AccessToken(SQLAlchemyBaseAccessTokenTable[UUID], Base):
    __tablename__ = "auth_sessions"
    # Use the adapter's instance protocol during type checking, as in its base model.
    if not TYPE_CHECKING:
        token: Mapped[str] = mapped_column(String(64), primary_key=True)
        user_id: Mapped[UUID] = mapped_column(
            ForeignKey("auth_users.id", ondelete="CASCADE"), index=True
        )


class StudentProfile(Base):
    __tablename__ = "student_profiles"
    __table_args__ = (
        CheckConstraint("length(trim(full_name)) > 0", name="profile_name_present"),
        CheckConstraint(
            "graduation_year BETWEEN 1900 AND 2100", name="graduation_year_range"
        ),
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("auth_users.id", ondelete="CASCADE"), primary_key=True
    )
    full_name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str | None] = mapped_column(String(25))
    college: Mapped[str | None] = mapped_column(String(180))
    degree: Mapped[str | None] = mapped_column(String(120))
    branch: Mapped[str | None] = mapped_column(String(120))
    graduation_year: Mapped[int | None]
    technical_skills: Mapped[list[str]] = mapped_column(
        ARRAY(String(80)), server_default="{}"
    )
    career_interests: Mapped[list[str]] = mapped_column(
        ARRAY(String(80)), server_default="{}"
    )
    target_roles: Mapped[list[str]] = mapped_column(
        ARRAY(String(80)), server_default="{}"
    )
    preferred_locations: Mapped[list[str]] = mapped_column(
        ARRAY(String(80)), server_default="{}"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Resume(Base):
    __tablename__ = "resumes"
    __table_args__ = (
        UniqueConstraint("id", "user_id", name="uq_resume_owner"),
        Index("ix_resume_library", "user_id", "deleted_at", "created_at"),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("auth_users.id", ondelete="RESTRICT")
    )
    last_number: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ResumeVersion(Base):
    __tablename__ = "resume_versions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["resume_id", "user_id"],
            ["resumes.id", "resumes.user_id"],
            ondelete="RESTRICT",
        ),
        UniqueConstraint("id", "user_id", name="uq_version_owner"),
        UniqueConstraint("id", "resume_id", "user_id", name="uq_match_source"),
        UniqueConstraint("resume_id", "number", name="uq_resume_number"),
        CheckConstraint("number > 0 AND size_bytes > 0", name="positive_version_size"),
        CheckConstraint(
            "status IN ('needs_review','ready','failed')", name="resume_status"
        ),
        Index("ix_version_library", "user_id", "resume_id", "deleted_at", "number"),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    resume_id: Mapped[UUID]
    user_id: Mapped[UUID]
    number: Mapped[int]
    filename: Mapped[str] = mapped_column(String(180))
    storage_id: Mapped[UUID] = mapped_column(unique=True)
    size_bytes: Mapped[int]
    content_type: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(20))
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    pages: Mapped[list[dict]] = mapped_column(JSONB, deferred=True)
    extraction: Mapped[dict] = mapped_column(JSONB, deferred=True)
    parsed: Mapped[dict] = mapped_column(JSONB, deferred=True)
    corrections: Mapped[dict | None] = mapped_column(JSONB, deferred=True)
    corrected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


IndexState = Literal["pending", "blocked", "indexing", "indexed", "failed"]


class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (
        ForeignKeyConstraint(
            ["source_version_id", "user_id"],
            ["resume_versions.id", "resume_versions.user_id"],
        ),
        UniqueConstraint("source_type", "source_version_id", name="uq_document_source"),
        UniqueConstraint(
            "id", "user_id", "dimensions", "embedding_model", name="uq_document_space"
        ),
        CheckConstraint(
            "status IN ('pending','blocked','indexing','indexed','failed')",
            name="document_state",
        ),
        CheckConstraint("dimensions BETWEEN 1 AND 16000", name="document_dimension"),
        CheckConstraint(
            "(source_type='resume' AND source_version_id IS NOT NULL AND study_title IS NULL) OR (source_type='study' AND source_version_id IS NULL AND study_title IS NOT NULL)",
            name="document_origin",
        ),
        Index("ix_document_scope", "user_id", "status", "source_type"),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("auth_users.id"))
    source_type: Mapped[str] = mapped_column(String(32))
    source_version_id: Mapped[UUID | None]
    study_title: Mapped[str | None] = mapped_column(String(180))
    content_hash: Mapped[str] = mapped_column(String(64))
    ingestion_version: Mapped[str] = mapped_column(String(128))
    embedding_model: Mapped[str] = mapped_column(String(200))
    dimensions: Mapped[int]
    status: Mapped[IndexState] = mapped_column(String(24))
    chunk_count: Mapped[int] = mapped_column(default=0)
    error_code: Mapped[str | None] = mapped_column(String(48))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    indexed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    attempt: Mapped[UUID | None]


class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    __table_args__ = (
        ForeignKeyConstraint(
            ["document_id", "user_id", "dimensions", "embedding_model"],
            [
                "documents.id",
                "documents.user_id",
                "documents.dimensions",
                "documents.embedding_model",
            ],
        ),
        UniqueConstraint("document_id", "chunk_index", name="uq_chunk_position"),
        CheckConstraint("vector_dims(embedding)=dimensions", name="chunk_dimension"),
        CheckConstraint(
            "start_offset>=0 AND end_offset>start_offset AND chunk_index>=0",
            name="chunk_offsets",
        ),
        Index("ix_chunk_scope", "user_id", "document_id"),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True)
    document_id: Mapped[UUID]
    user_id: Mapped[UUID]
    chunk_index: Mapped[int]
    page_number: Mapped[int | None]
    section: Mapped[str | None] = mapped_column(String(100))
    start_offset: Mapped[int]
    end_offset: Mapped[int]
    content: Mapped[str]
    content_hash: Mapped[str] = mapped_column(String(64))
    embedding_model: Mapped[str] = mapped_column(String(200))
    dimensions: Mapped[int]
    embedding: Mapped[list[float]] = mapped_column(VECTOR())


class JobDescription(Base):
    __tablename__ = "job_descriptions"
    __table_args__ = (
        UniqueConstraint("id", "user_id", name="uq_job_owner"),
        UniqueConstraint("user_id", "request_id", name="uq_job_request"),
        Index("ix_job_library", "user_id", "deleted_at", "created_at"),
        CheckConstraint(
            "length(trim(description_text)) BETWEEN 1 AND 12000", name="job_text"
        ),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("auth_users.id"))
    request_id: Mapped[UUID]
    company: Mapped[str | None] = mapped_column(String(180))
    role: Mapped[str | None] = mapped_column(String(180))
    location: Mapped[str | None] = mapped_column(String(180))
    source_url: Mapped[str | None] = mapped_column(String(2048))
    description_text: Mapped[str]
    revision: Mapped[int] = mapped_column(default=1)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class JobMatch(Base):
    __tablename__ = "job_matches"
    __table_args__ = (
        ForeignKeyConstraint(
            ["job_id", "user_id"], ["job_descriptions.id", "job_descriptions.user_id"]
        ),
        ForeignKeyConstraint(
            ["resume_version_id", "resume_id", "user_id"],
            [
                "resume_versions.id",
                "resume_versions.resume_id",
                "resume_versions.user_id",
            ],
        ),
        UniqueConstraint("id", "user_id", name="uq_match_owner"),
        UniqueConstraint("user_id", "request_id", name="uq_run_request"),
        Index("ix_job_history", "user_id", "job_id", "created_at"),
        Index("ix_match_source", "user_id", "resume_version_id"),
        CheckConstraint(
            "status IN ('queued','analyzing','retrieving','matching','validating','completed','needs_review','failed')",
            name="job_state",
        ),
        CheckConstraint(
            "(status='completed') = (result IS NOT NULL)", name="complete_report"
        ),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    request_id: Mapped[UUID]
    user_id: Mapped[UUID]
    job_id: Mapped[UUID]
    resume_id: Mapped[UUID]
    resume_version_id: Mapped[UUID]
    version_number: Mapped[int]
    filename: Mapped[str] = mapped_column(String(180))
    revision: Mapped[int]
    analysis_version: Mapped[str] = mapped_column(String(32), default="jd-v1")
    jd_snapshot: Mapped[dict] = mapped_column(JSONB, deferred=True)
    facts: Mapped[dict] = mapped_column(JSONB, deferred=True)
    result: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True), deferred=True)
    status: Mapped[str] = mapped_column(String(24))
    error_code: Mapped[str | None] = mapped_column(String(48))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SkillGap(Base):
    """Append-only student answers. Evidence stays on the immutable match."""

    __tablename__ = "skill_gaps"
    __table_args__ = (
        ForeignKeyConstraint(
            ["job_match_id", "user_id"], ["job_matches.id", "job_matches.user_id"]
        ),
        Index("ix_gap_latest", "user_id", "job_match_id", "requirement_id", "id"),
        CheckConstraint("answer IN ('have','learn','unsure')", name="gap_answer"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[UUID]
    job_match_id: Mapped[UUID]
    requirement_id: Mapped[str] = mapped_column(String(32))
    answer: Mapped[str] = mapped_column(String(12))
    source: Mapped[str] = mapped_column(String(24), default="student clarification")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class LearningPlan(Base):
    __tablename__ = "learning_plans"
    __table_args__ = (
        ForeignKeyConstraint(
            ["job_match_id", "user_id"], ["job_matches.id", "job_matches.user_id"]
        ),
        UniqueConstraint("id", "user_id", name="uq_plan_owner"),
        UniqueConstraint("id", "job_match_id", "user_id", name="uq_plan_source"),
        ForeignKeyConstraint(
            ["parent_id", "job_match_id", "user_id"],
            [
                "learning_plans.id",
                "learning_plans.job_match_id",
                "learning_plans.user_id",
            ],
            name="fk_plan_parent",
        ),
        UniqueConstraint("user_id", "request_id", name="uq_plan_request"),
        Index("ix_plan_library", "user_id", "created_at"),
        Index("ix_plan_match", "user_id", "job_match_id", "created_at"),
        CheckConstraint(
            "status IN ('draft','active','completed','archived')", name="plan_status"
        ),
        CheckConstraint(
            "stage IN ('queued','analyzing','retrieving','planning','validating','ready','failed')",
            name="plan_stage",
        ),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID]
    job_match_id: Mapped[UUID]
    parent_id: Mapped[UUID | None]
    request_id: Mapped[UUID]
    clarification_id: Mapped[int]
    preferences: Mapped[dict] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(16), default="draft")
    stage: Mapped[str] = mapped_column(String(16), default="queued")
    error_code: Mapped[str | None] = mapped_column(String(48))
    revision: Mapped[int] = mapped_column(default=1)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class LearningTask(Base):
    __tablename__ = "learning_tasks"
    __table_args__ = (
        ForeignKeyConstraint(
            ["plan_id", "user_id"], ["learning_plans.id", "learning_plans.user_id"]
        ),
        UniqueConstraint(
            "user_id",
            "plan_id",
            "position",
            name="uq_task_position",
            deferrable=True,
            initially="DEFERRED",
        ),
        CheckConstraint(
            "status IN ('not_started','in_progress','completed','dismissed')",
            name="task_status",
        ),
        CheckConstraint(
            "(status='completed') = (completed_at IS NOT NULL)", name="task_completion"
        ),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID]
    plan_id: Mapped[UUID]
    position: Mapped[int]
    details: Mapped[dict] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(16), default="not_started")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class TailoredResume(Base):
    """The run is the version identity. Failed runs never receive a version number."""

    __tablename__ = "tailored_resumes"
    __table_args__ = (
        ForeignKeyConstraint(
            ["match_id", "user_id"], ["job_matches.id", "job_matches.user_id"]
        ),
        UniqueConstraint("id", "user_id", name="uq_tailor_owner"),
        UniqueConstraint("id", "match_id", "user_id", name="uq_tailor_lineage"),
        ForeignKeyConstraint(
            ["parent_id", "match_id", "user_id"],
            [
                "tailored_resumes.id",
                "tailored_resumes.match_id",
                "tailored_resumes.user_id",
            ],
            name="fk_tailor_parent",
        ),
        UniqueConstraint("user_id", "match_id", "number", name="uq_tailor_number"),
        UniqueConstraint("user_id", "request_id", name="uq_tailor_request"),
        Index("ix_tailor_history", "user_id", "created_at"),
        CheckConstraint(
            "stage IN ('queued','analyzing','retrieving','matching','writing','validating','exporting','ready','failed')",
            name="tailor_stage",
        ),
        CheckConstraint(
            "(stage='ready') = (number IS NOT NULL) AND (number IS NULL OR (number > 0 AND content IS NOT NULL AND content_hash IS NOT NULL AND exports IS NOT NULL AND completed_at IS NOT NULL))",
            name="tailor_ready",
        ),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID]
    match_id: Mapped[UUID]
    request_id: Mapped[UUID]
    parent_id: Mapped[UUID | None]
    number: Mapped[int | None]
    edits: Mapped[dict] = mapped_column(JSONB)
    stage: Mapped[str] = mapped_column(String(16), default="queued")
    error_code: Mapped[str | None] = mapped_column(String(48))
    content: Mapped[dict | None] = mapped_column(
        JSONB(none_as_null=True), deferred=True
    )
    content_hash: Mapped[str | None] = mapped_column(String(64))
    exports: Mapped[dict | None] = mapped_column(
        JSONB(none_as_null=True), deferred=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ResumeQuiz(Base):
    __tablename__ = "resume_quizzes"
    __table_args__ = (
        ForeignKeyConstraint(
            ["version_id", "user_id"],
            ["tailored_resumes.id", "tailored_resumes.user_id"],
        ),
        UniqueConstraint("version_id", "user_id", name="uq_quiz_owner"),
        CheckConstraint(
            "jsonb_array_length(questions)=5 AND jsonb_array_length(answer_key)=5",
            name="five_questions",
        ),
    )
    version_id: Mapped[UUID] = mapped_column(primary_key=True)
    user_id: Mapped[UUID]
    questions: Mapped[list] = mapped_column(JSONB)
    answer_key: Mapped[list] = mapped_column(JSONB, deferred=True)


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"
    __table_args__ = (
        ForeignKeyConstraint(
            ["version_id", "user_id"],
            ["resume_quizzes.version_id", "resume_quizzes.user_id"],
        ),
        UniqueConstraint(
            "id", "version_id", "user_id", "passed", name="uq_attempt_result"
        ),
        UniqueConstraint(
            "user_id", "version_id", "request_id", name="uq_attempt_request"
        ),
        Index("ix_attempt_history", "user_id", "version_id", "created_at"),
        CheckConstraint(
            "score BETWEEN 0 AND 5 AND passed=(score>=4) AND jsonb_array_length(answers)=5",
            name="valid_grade",
        ),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    version_id: Mapped[UUID]
    user_id: Mapped[UUID]
    request_id: Mapped[UUID]
    answers: Mapped[list] = mapped_column(JSONB, deferred=True)
    score: Mapped[int]
    passed: Mapped[bool]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class ResumeUnlock(Base):
    __tablename__ = "resume_unlocks"
    __table_args__ = (
        ForeignKeyConstraint(
            ["attempt_id", "version_id", "user_id", "passed"],
            [
                "quiz_attempts.id",
                "quiz_attempts.version_id",
                "quiz_attempts.user_id",
                "quiz_attempts.passed",
            ],
        ),
        CheckConstraint("passed", name="unlock_pass_required"),
    )
    version_id: Mapped[UUID] = mapped_column(primary_key=True)
    user_id: Mapped[UUID]
    attempt_id: Mapped[UUID]
    passed: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class InterviewSession(Base):
    __tablename__ = "interview_sessions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["match_id", "user_id"], ["job_matches.id", "job_matches.user_id"]
        ),
        UniqueConstraint("id", "user_id", name="uq_interview_owner"),
        UniqueConstraint("user_id", "request_id", name="uq_interview_request"),
        Index("ix_interview_history", "user_id", "created_at"),
        Index("ix_interview_compare", "user_id", "comparison", "created_at"),
        CheckConstraint(
            "count BETWEEN 5 AND 10 AND current_index BETWEEN 0 AND count",
            name="interview_bounds",
        ),
        CheckConstraint(
            "status IN ('creating','in_progress','evaluating','completed','failed','abandoned')",
            name="interview_status",
        ),
        CheckConstraint(
            "plan IS NULL OR jsonb_array_length(plan)=count", name="interview_plan_size"
        ),
        CheckConstraint(
            "(status='completed') = (result IS NOT NULL) AND (result IS NULL OR (score IS NOT NULL AND score BETWEEN 0 AND 100 AND current_index=count AND completed_at IS NOT NULL))",
            name="interview_result",
        ),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("auth_users.id"))
    match_id: Mapped[UUID | None]
    request_id: Mapped[UUID]
    role: Mapped[str] = mapped_column(String(120))
    kind: Mapped[str] = mapped_column(String(16))
    difficulty: Mapped[str] = mapped_column(String(16))
    focus: Mapped[list[str]] = mapped_column(ARRAY(String(80)))
    count: Mapped[int]
    profile_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    comparison: Mapped[str] = mapped_column(String(64))
    rubric: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(16))
    stage: Mapped[str] = mapped_column(String(24))
    run_id: Mapped[UUID] = mapped_column(default=uuid4, unique=True)
    run_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    error_code: Mapped[str | None] = mapped_column(String(48))
    current_index: Mapped[int] = mapped_column(default=0)
    evaluated: Mapped[int] = mapped_column(default=0)
    retries: Mapped[int] = mapped_column(default=0)
    context_note: Mapped[str | None]
    plan: Mapped[list | None] = mapped_column(JSONB(none_as_null=True), deferred=True)
    result: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True), deferred=True)
    score: Mapped[int | None]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class InterviewAnswer(Base):
    __tablename__ = "interview_answers"
    __table_args__ = (
        ForeignKeyConstraint(
            ["session_id", "user_id"],
            ["interview_sessions.id", "interview_sessions.user_id"],
        ),
        UniqueConstraint(
            "id", "session_id", "user_id", name="uq_interview_answer_owner"
        ),
        UniqueConstraint("session_id", "question_id", name="uq_interview_question"),
        UniqueConstraint("session_id", "position", name="uq_interview_position"),
        UniqueConstraint("session_id", "request_id", name="uq_interview_submission"),
        CheckConstraint(
            "position BETWEEN 0 AND 9 AND length(trim(body)) BETWEEN 1 AND 1500",
            name="interview_answer_bounds",
        ),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID]
    user_id: Mapped[UUID]
    question_id: Mapped[UUID]
    request_id: Mapped[UUID]
    position: Mapped[int]
    body: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class InterviewPractice(Base):
    __tablename__ = "interview_practice"
    __table_args__ = (
        ForeignKeyConstraint(
            ["answer_id", "session_id", "user_id"],
            [
                "interview_answers.id",
                "interview_answers.session_id",
                "interview_answers.user_id",
            ],
        ),
        Index("ix_practice_owner", "user_id", "status", "created_at"),
        CheckConstraint(
            "status IN ('accepted','dismissed','completed') AND (status='completed')=(completed_at IS NOT NULL)",
            name="interview_practice_status",
        ),
    )
    answer_id: Mapped[UUID] = mapped_column(primary_key=True)
    session_id: Mapped[UUID]
    user_id: Mapped[UUID]
    topic: Mapped[str] = mapped_column(String(480))
    canonical: Mapped[str] = mapped_column(String(500))
    instruction: Mapped[str]
    status: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint("id", "user_id", name="uq_application_owner"),
        UniqueConstraint("user_id", "request_id", name="uq_application_request"),
        ForeignKeyConstraint(
            ["job_id", "user_id"], ["job_descriptions.id", "job_descriptions.user_id"]
        ),
        ForeignKeyConstraint(
            ["version_id", "user_id"],
            ["tailored_resumes.id", "tailored_resumes.user_id"],
        ),
        CheckConstraint(
            "status IN ('Interested','Preparing','Applied','Online Assessment','Interview','Offer','Rejected')",
            name="application_status",
        ),
        Index("ix_app_status", "user_id", "status", "updated_at"),
        Index("ix_app_recent", "user_id", "updated_at"),
        Index("ix_app_deadline", "user_id", "deadline"),
        Index("ix_app_applied", "user_id", "applied_at"),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("auth_users.id"))
    request_id: Mapped[UUID]
    company: Mapped[str] = mapped_column(String(180))
    role: Mapped[str] = mapped_column(String(180))
    status: Mapped[str] = mapped_column(String(24))
    job_id: Mapped[UUID | None]
    version_id: Mapped[UUID | None]
    applied_at: Mapped[date | None]
    deadline: Mapped[date | None]
    rounds: Mapped[list[dict]] = mapped_column(JSONB)
    notes: Mapped[str]
    next_action: Mapped[str]
    next_date: Mapped[date | None]
    revision: Mapped[int] = mapped_column(default=1)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class ApplicationEvent(Base):
    __tablename__ = "application_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["application_id", "user_id"],
            ["applications.id", "applications.user_id"],
            ondelete="CASCADE",
        ),
        UniqueConstraint(
            "user_id", "application_id", "request_id", name="uq_event_request"
        ),
        UniqueConstraint(
            "user_id", "application_id", "revision", name="uq_event_revision"
        ),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    application_id: Mapped[UUID]
    user_id: Mapped[UUID]
    revision: Mapped[int]
    request_id: Mapped[UUID]
    event_type: Mapped[str]
    details: Mapped[list[str]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp()
    )


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (
        UniqueConstraint("id", "user_id", name="uq_conversation_owner"),
        UniqueConstraint("user_id", "request_id", name="uq_conversation_request"),
        Index("ix_recent_chat", "user_id", "updated_at"),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("auth_users.id"))
    request_id: Mapped[UUID]
    title: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class AgentRun(Base):
    __tablename__ = "agent_runs"
    __table_args__ = (
        ForeignKeyConstraint(
            ["conversation_id", "user_id"],
            ["conversations.id", "conversations.user_id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["application_id", "user_id"],
            ["applications.id", "applications.user_id"],
            ondelete="CASCADE",
        ),
        UniqueConstraint("user_id", "request_id", name="uq_agent_request"),
        UniqueConstraint("id", "conversation_id", "user_id", name="uq_agent_chat"),
        CheckConstraint(
            "(workflow='career_chat' AND conversation_id IS NOT NULL AND application_id IS NULL) OR (workflow='application_review' AND application_id IS NOT NULL AND conversation_id IS NULL)",
            name="agent_target",
        ),
        Index("ix_agent_admission", "user_id", "workflow", "started_at"),
        Index("ix_agent_chat", "user_id", "conversation_id", "started_at"),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID]
    workflow: Mapped[str]
    request_id: Mapped[UUID]
    conversation_id: Mapped[UUID | None]
    application_id: Mapped[UUID | None]
    revision: Mapped[int | None]
    status: Mapped[str]
    error_code: Mapped[str | None]
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp()
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        ForeignKeyConstraint(
            ["run_id", "conversation_id", "user_id"],
            ["agent_runs.id", "agent_runs.conversation_id", "agent_runs.user_id"],
            ondelete="CASCADE",
        ),
        UniqueConstraint("run_id", "role", name="uq_message_role"),
        CheckConstraint("role IN ('user','assistant')", name="message_role"),
        Index("ix_chat_history", "user_id", "conversation_id", "id"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[UUID]
    conversation_id: Mapped[UUID]
    run_id: Mapped[UUID]
    role: Mapped[str]
    content: Mapped[str]
    scope: Mapped[str]
    citations: Mapped[list[dict]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp()
    )
