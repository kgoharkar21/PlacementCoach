from datetime import datetime
from uuid import UUID, uuid4

from fastapi_users_db_sqlalchemy import SQLAlchemyBaseUserTableUUID
from fastapi_users_db_sqlalchemy.access_token import SQLAlchemyBaseAccessTokenTable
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
