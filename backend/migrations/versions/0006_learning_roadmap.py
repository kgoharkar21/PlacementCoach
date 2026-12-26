"""roadmap

Revision ID: 0006_learning
Revises: 0005_jobs
Created: 2026-12-25 23:14:44.002488
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0006_learning"
down_revision = "0005_jobs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_unique_constraint("uq_match_owner", "job_matches", ["id", "user_id"])
    op.create_table(
        "learning_plans",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("job_match_id", sa.Uuid(), nullable=False),
        sa.Column("parent_id", sa.Uuid(), nullable=True),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("clarification_id", sa.Integer(), nullable=False),
        sa.Column(
            "preferences", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("stage", sa.String(length=16), nullable=False),
        sa.Column("error_code", sa.String(length=48), nullable=True),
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
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "stage IN ('queued','analyzing','retrieving','planning','validating','ready','failed')",
            name="plan_stage",
        ),
        sa.CheckConstraint(
            "status IN ('draft','active','completed','archived')", name="plan_status"
        ),
        sa.ForeignKeyConstraint(
            ["job_match_id", "user_id"],
            ["job_matches.id", "job_matches.user_id"],
        ),
        sa.ForeignKeyConstraint(
            ["parent_id", "job_match_id", "user_id"],
            [
                "learning_plans.id",
                "learning_plans.job_match_id",
                "learning_plans.user_id",
            ],
            name="fk_plan_parent",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id", "job_match_id", "user_id", name="uq_plan_source"),
        sa.UniqueConstraint("id", "user_id", name="uq_plan_owner"),
        sa.UniqueConstraint("user_id", "request_id", name="uq_plan_request"),
    )
    op.create_index(
        "ix_plan_library", "learning_plans", ["user_id", "created_at"], unique=False
    )
    op.create_index(
        "ix_plan_match",
        "learning_plans",
        ["user_id", "job_match_id", "created_at"],
        unique=False,
    )
    op.create_table(
        "skill_gaps",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("job_match_id", sa.Uuid(), nullable=False),
        sa.Column("requirement_id", sa.String(length=32), nullable=False),
        sa.Column("answer", sa.String(length=12), nullable=False),
        sa.Column("source", sa.String(length=24), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("answer IN ('have','learn','unsure')", name="gap_answer"),
        sa.ForeignKeyConstraint(
            ["job_match_id", "user_id"],
            ["job_matches.id", "job_matches.user_id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_gap_latest",
        "skill_gaps",
        ["user_id", "job_match_id", "requirement_id", "id"],
        unique=False,
    )
    op.create_table(
        "learning_tasks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("plan_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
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
            "(status='completed') = (completed_at IS NOT NULL)", name="task_completion"
        ),
        sa.CheckConstraint(
            "status IN ('not_started','in_progress','completed','dismissed')",
            name="task_status",
        ),
        sa.ForeignKeyConstraint(
            ["plan_id", "user_id"],
            ["learning_plans.id", "learning_plans.user_id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "plan_id",
            "position",
            deferrable=True,
            initially="DEFERRED",
            name="uq_task_position",
        ),
    )
    op.add_column(
        "documents", sa.Column("study_title", sa.String(length=180), nullable=True)
    )
    op.alter_column(
        "documents", "source_version_id", existing_type=sa.UUID(), nullable=True
    )
    op.create_check_constraint(
        "document_origin",
        "documents",
        "(source_type='resume' AND source_version_id IS NOT NULL AND study_title IS NULL) OR (source_type='study' AND source_version_id IS NULL AND study_title IS NOT NULL)",
    )


def downgrade() -> None:
    # Older schemas cannot represent private study notes. Require an explicit retention decision.
    op.drop_constraint("document_origin", "documents", type_="check")
    op.alter_column(
        "documents", "source_version_id", existing_type=sa.UUID(), nullable=False
    )
    op.drop_column("documents", "study_title")
    op.drop_table("learning_tasks")
    op.drop_index("ix_gap_latest", table_name="skill_gaps")
    op.drop_table("skill_gaps")
    op.drop_index("ix_plan_match", table_name="learning_plans")
    op.drop_index("ix_plan_library", table_name="learning_plans")
    op.drop_table("learning_plans")
    op.drop_constraint("uq_match_owner", "job_matches", type_="unique")
