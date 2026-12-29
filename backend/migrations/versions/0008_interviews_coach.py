"""coach

Revision ID: 0008_interviews
Revises: 0007_tailor
Created: 2026-12-28 12:46:28.900087
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0008_interviews"
down_revision = "0007_tailor"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "interview_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("match_id", sa.Uuid(), nullable=True),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(length=120), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("difficulty", sa.String(length=16), nullable=False),
        sa.Column("focus", postgresql.ARRAY(sa.String(length=80)), nullable=False),
        sa.Column("count", sa.Integer(), nullable=False),
        sa.Column("profile_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("comparison", sa.String(length=64), nullable=False),
        sa.Column("rubric", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("stage", sa.String(length=24), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column(
            "run_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("error_code", sa.String(length=48), nullable=True),
        sa.Column("current_index", sa.Integer(), nullable=False),
        sa.Column("evaluated", sa.Integer(), nullable=False),
        sa.Column("retries", sa.Integer(), nullable=False),
        sa.Column("context_note", sa.String(), nullable=True),
        sa.Column(
            "plan",
            postgresql.JSONB(none_as_null=True, astext_type=sa.Text()),
            nullable=True,
        ),
        sa.Column(
            "result",
            postgresql.JSONB(none_as_null=True, astext_type=sa.Text()),
            nullable=True,
        ),
        sa.Column("score", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("answered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "(status='completed') = (result IS NOT NULL) AND (result IS NULL OR (score IS NOT NULL AND score BETWEEN 0 AND 100 AND current_index=count AND completed_at IS NOT NULL))",
            name="interview_result",
        ),
        sa.CheckConstraint(
            "status IN ('creating','in_progress','evaluating','completed','failed','abandoned')",
            name="interview_status",
        ),
        sa.CheckConstraint(
            "count BETWEEN 5 AND 10 AND current_index BETWEEN 0 AND count",
            name="interview_bounds",
        ),
        sa.CheckConstraint(
            "plan IS NULL OR jsonb_array_length(plan)=count", name="interview_plan_size"
        ),
        sa.ForeignKeyConstraint(
            ["match_id", "user_id"],
            ["job_matches.id", "job_matches.user_id"],
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["auth_users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id", "user_id", name="uq_interview_owner"),
        sa.UniqueConstraint("run_id"),
        sa.UniqueConstraint("user_id", "request_id", name="uq_interview_request"),
    )
    op.create_index(
        "ix_interview_compare",
        "interview_sessions",
        ["user_id", "comparison", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_interview_history",
        "interview_sessions",
        ["user_id", "created_at"],
        unique=False,
    )
    op.create_table(
        "interview_answers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("question_id", sa.Uuid(), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("body", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "position BETWEEN 0 AND 9 AND length(trim(body)) BETWEEN 1 AND 1500",
            name="interview_answer_bounds",
        ),
        sa.ForeignKeyConstraint(
            ["session_id", "user_id"],
            ["interview_sessions.id", "interview_sessions.user_id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "id", "session_id", "user_id", name="uq_interview_answer_owner"
        ),
        sa.UniqueConstraint("session_id", "position", name="uq_interview_position"),
        sa.UniqueConstraint("session_id", "question_id", name="uq_interview_question"),
        sa.UniqueConstraint("session_id", "request_id", name="uq_interview_submission"),
    )
    op.create_table(
        "interview_practice",
        sa.Column("answer_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("topic", sa.String(length=480), nullable=False),
        sa.Column("canonical", sa.String(length=500), nullable=False),
        sa.Column("instruction", sa.String(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('accepted','dismissed','completed') AND (status='completed')=(completed_at IS NOT NULL)",
            name="interview_practice_status",
        ),
        sa.ForeignKeyConstraint(
            ["answer_id", "session_id", "user_id"],
            [
                "interview_answers.id",
                "interview_answers.session_id",
                "interview_answers.user_id",
            ],
        ),
        sa.PrimaryKeyConstraint("answer_id"),
    )
    op.create_index(
        "ix_practice_owner",
        "interview_practice",
        ["user_id", "status", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_practice_owner", table_name="interview_practice")
    op.drop_table("interview_practice")
    op.drop_table("interview_answers")
    op.drop_index("ix_interview_history", table_name="interview_sessions")
    op.drop_index("ix_interview_compare", table_name="interview_sessions")
    op.drop_table("interview_sessions")
