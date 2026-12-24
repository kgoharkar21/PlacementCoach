"""Private source resumes and version-scoped evidence, review and trash."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0003_resume_library"
down_revision = "0002_student_accounts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    timestamp = sa.DateTime(timezone=True)
    op.create_table(
        "resumes",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("auth_users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("last_number", sa.Integer(), nullable=False),
        sa.Column(
            "created_at", timestamp, server_default=sa.func.now(), nullable=False
        ),
        sa.Column("deleted_at", timestamp),
        sa.UniqueConstraint("id", "user_id", name="uq_resume_owner"),
    )
    op.create_index(
        "ix_resume_library", "resumes", ["user_id", "deleted_at", "created_at"]
    )
    op.create_table(
        "resume_versions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("resume_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("filename", sa.String(180), nullable=False),
        sa.Column("storage_id", sa.Uuid(), unique=True, nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("content_type", sa.String(32), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column(
            "uploaded_at", timestamp, server_default=sa.func.now(), nullable=False
        ),
        sa.Column("pages", JSONB(), nullable=False),
        sa.Column("extraction", JSONB(), nullable=False),
        sa.Column("parsed", JSONB(), nullable=False),
        sa.Column("corrections", JSONB()),
        sa.Column("corrected_at", timestamp),
        sa.Column("confirmed_at", timestamp),
        sa.Column("deleted_at", timestamp),
        sa.ForeignKeyConstraint(
            ["resume_id", "user_id"],
            ["resumes.id", "resumes.user_id"],
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("resume_id", "number", name="uq_resume_number"),
        sa.CheckConstraint(
            "number > 0 AND size_bytes > 0", name="positive_version_size"
        ),
        sa.CheckConstraint(
            "status IN ('needs_review','ready','failed')", name="resume_status"
        ),
    )
    op.create_index(
        "ix_version_library",
        "resume_versions",
        ["user_id", "resume_id", "deleted_at", "number"],
    )


def downgrade() -> None:
    op.drop_table("resume_versions")
    op.drop_table("resumes")
