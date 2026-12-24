"""rag_documents

Revision ID: 0004_rag_documents
Revises: 0003_resume_library
Created: 2026-12-25 00:43:04.482609
"""

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import VECTOR

revision = "0004_rag_documents"
down_revision = "0003_resume_library"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_unique_constraint(
        "uq_version_owner", "resume_versions", ["id", "user_id"]
    )
    op.create_table(
        "documents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("source_version_id", sa.Uuid(), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("ingestion_version", sa.String(length=128), nullable=False),
        sa.Column("embedding_model", sa.String(length=200), nullable=False),
        sa.Column("dimensions", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("chunk_count", sa.Integer(), nullable=False),
        sa.Column("error_code", sa.String(length=48), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("indexed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("lease_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("attempt", sa.Uuid(), nullable=True),
        sa.CheckConstraint(
            "status IN ('pending','blocked','indexing','indexed','failed')",
            name="document_state",
        ),
        sa.CheckConstraint("dimensions BETWEEN 1 AND 16000", name="document_dimension"),
        sa.ForeignKeyConstraint(
            ["source_version_id", "user_id"],
            ["resume_versions.id", "resume_versions.user_id"],
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["auth_users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "id", "user_id", "dimensions", "embedding_model", name="uq_document_space"
        ),
        sa.UniqueConstraint(
            "source_type", "source_version_id", name="uq_document_source"
        ),
    )
    op.create_index(
        "ix_document_scope",
        "documents",
        ["user_id", "status", "source_type"],
        unique=False,
    )
    op.create_table(
        "document_chunks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=True),
        sa.Column("section", sa.String(length=100), nullable=True),
        sa.Column("start_offset", sa.Integer(), nullable=False),
        sa.Column("end_offset", sa.Integer(), nullable=False),
        sa.Column("content", sa.String(), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("embedding_model", sa.String(length=200), nullable=False),
        sa.Column("dimensions", sa.Integer(), nullable=False),
        sa.Column("embedding", VECTOR(), nullable=False),
        sa.CheckConstraint(
            "start_offset>=0 AND end_offset>start_offset AND chunk_index>=0",
            name="chunk_offsets",
        ),
        sa.CheckConstraint("vector_dims(embedding)=dimensions", name="chunk_dimension"),
        sa.ForeignKeyConstraint(
            ["document_id", "user_id", "dimensions", "embedding_model"],
            [
                "documents.id",
                "documents.user_id",
                "documents.dimensions",
                "documents.embedding_model",
            ],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("document_id", "chunk_index", name="uq_chunk_position"),
    )
    op.create_index(
        "ix_chunk_scope", "document_chunks", ["user_id", "document_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_chunk_scope", table_name="document_chunks")
    op.drop_table("document_chunks")
    op.drop_index("ix_document_scope", table_name="documents")
    op.drop_table("documents")
    op.drop_constraint("uq_version_owner", "resume_versions", type_="unique")
    # Keep the shared extension for other database objects.
