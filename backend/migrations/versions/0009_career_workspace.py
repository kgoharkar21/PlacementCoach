"""workspace

Revision ID: 0009_career
Revises: 0008_interviews
Created: 2026-12-30 16:02:15.680435
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0009_career"
down_revision = "0008_interviews"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "conversations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=80), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["auth_users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id", "user_id", name="uq_conversation_owner"),
        sa.UniqueConstraint("user_id", "request_id", name="uq_conversation_request"),
    )
    op.create_index(
        "ix_recent_chat", "conversations", ["user_id", "updated_at"], unique=False
    )
    op.create_table(
        "applications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("company", sa.String(length=180), nullable=False),
        sa.Column("role", sa.String(length=180), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("job_id", sa.Uuid(), nullable=True),
        sa.Column("version_id", sa.Uuid(), nullable=True),
        sa.Column("applied_at", sa.Date(), nullable=True),
        sa.Column("deadline", sa.Date(), nullable=True),
        sa.Column("rounds", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("notes", sa.String(), nullable=False),
        sa.Column("next_action", sa.String(), nullable=False),
        sa.Column("next_date", sa.Date(), nullable=True),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('Interested','Preparing','Applied','Online Assessment','Interview','Offer','Rejected')",
            name="application_status",
        ),
        sa.ForeignKeyConstraint(
            ["job_id", "user_id"],
            ["job_descriptions.id", "job_descriptions.user_id"],
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["auth_users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["version_id", "user_id"],
            ["tailored_resumes.id", "tailored_resumes.user_id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id", "user_id", name="uq_application_owner"),
        sa.UniqueConstraint("user_id", "request_id", name="uq_application_request"),
    )
    op.create_index(
        "ix_app_applied", "applications", ["user_id", "applied_at"], unique=False
    )
    op.create_index(
        "ix_app_deadline", "applications", ["user_id", "deadline"], unique=False
    )
    op.create_index(
        "ix_app_recent", "applications", ["user_id", "updated_at"], unique=False
    )
    op.create_index(
        "ix_app_status",
        "applications",
        ["user_id", "status", "updated_at"],
        unique=False,
    )
    op.create_table(
        "agent_runs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("workflow", sa.String(), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=True),
        sa.Column("application_id", sa.Uuid(), nullable=True),
        sa.Column("revision", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("error_code", sa.String(), nullable=True),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("clock_timestamp()"),
            nullable=False,
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "(workflow='career_chat' AND conversation_id IS NOT NULL AND application_id IS NULL) OR (workflow='application_review' AND application_id IS NOT NULL AND conversation_id IS NULL)",
            name="agent_target",
        ),
        sa.ForeignKeyConstraint(
            ["application_id", "user_id"],
            ["applications.id", "applications.user_id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["conversation_id", "user_id"],
            ["conversations.id", "conversations.user_id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id", "conversation_id", "user_id", name="uq_agent_chat"),
        sa.UniqueConstraint("user_id", "request_id", name="uq_agent_request"),
    )
    op.create_index(
        "ix_agent_admission",
        "agent_runs",
        ["user_id", "workflow", "started_at"],
        unique=False,
    )
    op.create_index(
        "ix_agent_chat",
        "agent_runs",
        ["user_id", "conversation_id", "started_at"],
        unique=False,
    )
    op.create_table(
        "application_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("application_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("event_type", sa.String(), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("clock_timestamp()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["application_id", "user_id"],
            ["applications.id", "applications.user_id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id", "application_id", "request_id", name="uq_event_request"
        ),
        sa.UniqueConstraint(
            "user_id", "application_id", "revision", name="uq_event_revision"
        ),
    )
    op.create_table(
        "messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("content", sa.String(), nullable=False),
        sa.Column("scope", sa.String(), nullable=False),
        sa.Column("citations", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("clock_timestamp()"),
            nullable=False,
        ),
        sa.CheckConstraint("role IN ('user','assistant')", name="message_role"),
        sa.ForeignKeyConstraint(
            ["run_id", "conversation_id", "user_id"],
            ["agent_runs.id", "agent_runs.conversation_id", "agent_runs.user_id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("run_id", "role", name="uq_message_role"),
    )
    op.create_index(
        "ix_chat_history",
        "messages",
        ["user_id", "conversation_id", "id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_chat_history", table_name="messages")
    op.drop_table("messages")
    op.drop_table("application_events")
    op.drop_index("ix_agent_chat", table_name="agent_runs")
    op.drop_index("ix_agent_admission", table_name="agent_runs")
    op.drop_table("agent_runs")
    op.drop_index("ix_app_status", table_name="applications")
    op.drop_index("ix_app_recent", table_name="applications")
    op.drop_index("ix_app_deadline", table_name="applications")
    op.drop_index("ix_app_applied", table_name="applications")
    op.drop_table("applications")
    op.drop_index("ix_recent_chat", table_name="conversations")
    op.drop_table("conversations")
