from datetime import datetime
from uuid import UUID

from fastapi_users_db_sqlalchemy import SQLAlchemyBaseUserTableUUID
from fastapi_users_db_sqlalchemy.access_token import SQLAlchemyBaseAccessTokenTable
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import ARRAY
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
