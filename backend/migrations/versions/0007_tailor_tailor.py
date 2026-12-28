"""tailor

Revision ID: 0007_tailor
Revises: 0006_learning
Created: 2026-12-26 11:43:31.271916
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0007_tailor"
down_revision = "0006_learning"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tailored_resumes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("match_id", sa.Uuid(), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("parent_id", sa.Uuid(), nullable=True),
        sa.Column("number", sa.Integer(), nullable=True),
        sa.Column("edits", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("stage", sa.String(length=16), nullable=False),
        sa.Column("error_code", sa.String(length=48), nullable=True),
        sa.Column(
            "content",
            postgresql.JSONB(none_as_null=True, astext_type=sa.Text()),
            nullable=True,
        ),
        sa.Column("content_hash", sa.String(length=64), nullable=True),
        sa.Column(
            "exports",
            postgresql.JSONB(none_as_null=True, astext_type=sa.Text()),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "(stage='ready') = (number IS NOT NULL) AND (number IS NULL OR (number > 0 AND content IS NOT NULL AND content_hash IS NOT NULL AND exports IS NOT NULL AND completed_at IS NOT NULL))",
            name="tailor_ready",
        ),
        sa.CheckConstraint(
            "stage IN ('queued','analyzing','retrieving','matching','writing','validating','exporting','ready','failed')",
            name="tailor_stage",
        ),
        sa.ForeignKeyConstraint(
            ["match_id", "user_id"],
            ["job_matches.id", "job_matches.user_id"],
        ),
        sa.ForeignKeyConstraint(
            ["parent_id", "match_id", "user_id"],
            [
                "tailored_resumes.id",
                "tailored_resumes.match_id",
                "tailored_resumes.user_id",
            ],
            name="fk_tailor_parent",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id", "match_id", "user_id", name="uq_tailor_lineage"),
        sa.UniqueConstraint("id", "user_id", name="uq_tailor_owner"),
        sa.UniqueConstraint("user_id", "match_id", "number", name="uq_tailor_number"),
        sa.UniqueConstraint("user_id", "request_id", name="uq_tailor_request"),
    )
    op.create_index(
        "ix_tailor_history", "tailored_resumes", ["user_id", "created_at"], unique=False
    )
    op.create_table(
        "resume_quizzes",
        sa.Column("version_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("questions", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "answer_key", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.CheckConstraint(
            "jsonb_array_length(questions)=5 AND jsonb_array_length(answer_key)=5",
            name="five_questions",
        ),
        sa.ForeignKeyConstraint(
            ["version_id", "user_id"],
            ["tailored_resumes.id", "tailored_resumes.user_id"],
        ),
        sa.PrimaryKeyConstraint("version_id"),
        sa.UniqueConstraint("version_id", "user_id", name="uq_quiz_owner"),
    )
    op.create_table(
        "quiz_attempts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("answers", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "score BETWEEN 0 AND 5 AND passed=(score>=4) AND jsonb_array_length(answers)=5",
            name="valid_grade",
        ),
        sa.ForeignKeyConstraint(
            ["version_id", "user_id"],
            ["resume_quizzes.version_id", "resume_quizzes.user_id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "id", "version_id", "user_id", "passed", name="uq_attempt_result"
        ),
        sa.UniqueConstraint(
            "user_id", "version_id", "request_id", name="uq_attempt_request"
        ),
    )
    op.create_index(
        "ix_attempt_history",
        "quiz_attempts",
        ["user_id", "version_id", "created_at"],
        unique=False,
    )
    op.create_table(
        "resume_unlocks",
        sa.Column("version_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("attempt_id", sa.Uuid(), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("passed", name="unlock_pass_required"),
        sa.ForeignKeyConstraint(
            ["attempt_id", "version_id", "user_id", "passed"],
            [
                "quiz_attempts.id",
                "quiz_attempts.version_id",
                "quiz_attempts.user_id",
                "quiz_attempts.passed",
            ],
        ),
        sa.PrimaryKeyConstraint("version_id"),
    )

    op.execute("""
        CREATE FUNCTION prevent_tailor_update() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Finalized resume records are immutable';
        END;
        $$
    """)
    op.execute("""CREATE TRIGGER immutable_tailor BEFORE UPDATE ON tailored_resumes
        FOR EACH ROW WHEN (OLD.stage = 'ready') EXECUTE FUNCTION prevent_tailor_update()""")
    for table in ("resume_quizzes", "quiz_attempts", "resume_unlocks"):
        op.execute(
            f"CREATE TRIGGER immutable_record BEFORE UPDATE ON {table} FOR EACH ROW EXECUTE FUNCTION prevent_tailor_update()"
        )


def downgrade() -> None:
    op.drop_table("resume_unlocks")
    op.drop_index("ix_attempt_history", table_name="quiz_attempts")
    op.drop_table("quiz_attempts")
    op.drop_table("resume_quizzes")
    op.drop_index("ix_tailor_history", table_name="tailored_resumes")
    op.drop_table("tailored_resumes")
    op.execute("DROP FUNCTION prevent_tailor_update()")
