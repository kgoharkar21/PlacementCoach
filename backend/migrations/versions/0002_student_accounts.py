"""Add FastAPI Users identities, revocable sessions and student profiles."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import ARRAY

revision = "0002_student_accounts"
down_revision = "0001_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "auth_users",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("hashed_password", sa.String(1024), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("is_superuser", sa.Boolean(), nullable=False),
        sa.Column("is_verified", sa.Boolean(), nullable=False),
        sa.Column("last_login", sa.DateTime(timezone=True)),
        sa.CheckConstraint("email = lower(email)", name="canonical_email"),
    )
    op.create_index("ix_auth_users_email", "auth_users", ["email"], unique=True)
    op.create_table(
        "auth_sessions",
        sa.Column("token", sa.String(64), primary_key=True),
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("auth_users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    for column in ("user_id", "created_at"):
        op.create_index(f"ix_auth_sessions_{column}", "auth_sessions", [column])
    op.create_table(
        "student_profiles",
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("auth_users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("full_name", sa.String(120), nullable=False),
        sa.Column("phone", sa.String(25)),
        sa.Column("college", sa.String(180)),
        sa.Column("degree", sa.String(120)),
        sa.Column("branch", sa.String(120)),
        sa.Column("graduation_year", sa.Integer()),
        *(
            sa.Column(field, ARRAY(sa.String(80)), nullable=False, server_default="{}")
            for field in (
                "technical_skills",
                "career_interests",
                "target_roles",
                "preferred_locations",
            )
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint("length(trim(full_name)) > 0", name="profile_name_present"),
        sa.CheckConstraint(
            "graduation_year BETWEEN 1900 AND 2100", name="graduation_year_range"
        ),
    )


def downgrade() -> None:
    op.drop_table("student_profiles")
    op.drop_table("auth_sessions")
    op.drop_table("auth_users")
