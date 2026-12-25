"""jobs

Revision ID: 0005_jobs
Revises: 0004_rag_documents
Created: 2026-12-25 22:18:08.092384
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0005_jobs"
down_revision = "0004_rag_documents"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "job_descriptions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("company", sa.String(length=180), nullable=True),
        sa.Column("role", sa.String(length=180), nullable=True),
        sa.Column("location", sa.String(length=180), nullable=True),
        sa.Column("source_url", sa.String(length=2048), nullable=True),
        sa.Column("description_text", sa.String(), nullable=False),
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
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "length(trim(description_text)) BETWEEN 1 AND 12000", name="job_text"
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["auth_users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id", "user_id", name="uq_job_owner"),
        sa.UniqueConstraint("user_id", "request_id", name="uq_job_request"),
    )
    op.create_index(
        "ix_job_library",
        "job_descriptions",
        ["user_id", "deleted_at", "created_at"],
        unique=False,
    )
    op.create_unique_constraint(
        "uq_match_source", "resume_versions", ["id", "resume_id", "user_id"]
    )
    op.create_table(
        "job_matches",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("job_id", sa.Uuid(), nullable=False),
        sa.Column("resume_id", sa.Uuid(), nullable=False),
        sa.Column("resume_version_id", sa.Uuid(), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("filename", sa.String(length=180), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("analysis_version", sa.String(length=32), nullable=False),
        sa.Column(
            "jd_snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column("facts", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "result",
            postgresql.JSONB(none_as_null=True, astext_type=sa.Text()),
            nullable=True,
        ),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("error_code", sa.String(length=48), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "(status='completed') = (result IS NOT NULL)", name="complete_report"
        ),
        sa.CheckConstraint(
            "status IN ('queued','analyzing','retrieving','matching','validating','completed','needs_review','failed')",
            name="job_state",
        ),
        sa.ForeignKeyConstraint(
            ["job_id", "user_id"],
            ["job_descriptions.id", "job_descriptions.user_id"],
        ),
        sa.ForeignKeyConstraint(
            ["resume_version_id", "resume_id", "user_id"],
            [
                "resume_versions.id",
                "resume_versions.resume_id",
                "resume_versions.user_id",
            ],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "request_id", name="uq_run_request"),
    )
    op.create_index(
        "ix_job_history",
        "job_matches",
        ["user_id", "job_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_match_source", "job_matches", ["user_id", "resume_version_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_match_source", table_name="job_matches")
    op.drop_index("ix_job_history", table_name="job_matches")
    op.drop_table("job_matches")
    op.drop_constraint("uq_match_source", "resume_versions", type_="unique")
    op.drop_index("ix_job_library", table_name="job_descriptions")
    op.drop_table("job_descriptions")
