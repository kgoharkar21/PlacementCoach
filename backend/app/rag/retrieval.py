"""Exact pgvector ranking within an already-authorized materialized candidate set."""

from uuid import UUID

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import PublicError
from app.models import Document, DocumentChunk, Resume, ResumeVersion
from app.rag.ingest import Indexer
from app.rag.providers import invoke, vectors
from app.rag.sources import unavailable, visible
from app.schemas.rag import Hit, Search, SourceChunk


def candidates(engine: Indexer, owner: UUID) -> Select:
    return (
        select(
            DocumentChunk.id.label("chunk_id"),
            Document.id.label("document_id"),
            Document.source_type,
            Resume.id.label("source_id"),
            ResumeVersion.id.label("source_version_id"),
            ResumeVersion.number.label("source_version"),
            DocumentChunk.page_number,
            DocumentChunk.section,
            DocumentChunk.start_offset,
            DocumentChunk.end_offset,
            DocumentChunk.content.label("text"),
            DocumentChunk.chunk_index,
            DocumentChunk.content_hash,
            DocumentChunk.embedding,
        )
        .select_from(DocumentChunk)
        .join(Document)
        .join(ResumeVersion, ResumeVersion.id == Document.source_version_id)
        .join(Resume)
        .where(
            *visible(owner),
            DocumentChunk.user_id == owner,
            Document.status == "indexed",
            Document.embedding_model == engine.model,
            Document.dimensions == engine.dim,
            Document.ingestion_version == engine.version,
        )
    )


async def search(
    db: AsyncSession, engine: Indexer, owner: UUID, request: Search
) -> list[Hit]:
    embed = engine.providers.embedding
    if embed is None:
        raise PublicError(503, "embedding_unavailable", "Embeddings are unavailable.")
    stmt = candidates(engine, owner).where(Document.source_type == request.source_type)
    if request.document_ids:
        stmt = stmt.where(Document.id.in_(request.document_ids))
    for column, value in (
        (Resume.id, request.source_id),
        (ResumeVersion.number, request.source_version),
        (DocumentChunk.page_number, request.page_number),
        (DocumentChunk.section, request.section),
    ):
        if value is not None:
            stmt = stmt.where(column == value)
    await db.commit()
    prefix = getattr(embed, "prefix_length", None)
    if prefix and await invoke(prefix, request.query) < len(request.query):
        raise PublicError(422, "query_limit", "Shorten the query.")
    vector = vectors([await invoke(embed.embed_query, request.query)], 1, engine.dim)[0]
    scoped = stmt.cte("authorized").prefix_with("MATERIALIZED")
    v = scoped.c.embedding
    cfg = engine.cfg
    score = (
        1 - v.cosine_distance(vector)
        if cfg.rag_metric == "cosine"
        else 1 / (1 + v.l2_distance(vector))
    )
    threshold = cfg.rag_threshold if request.min_score is None else request.min_score
    ranked = (
        select(*(c for c in scoped.c if c.key != "embedding"), score.label("score"))
        .where(score >= threshold)
        .order_by(score.desc(), scoped.c.chunk_id)
        .limit(request.top_k or cfg.rag_top_k)
    )
    return [Hit.model_validate(row) for row in (await db.execute(ranked)).mappings()]


async def citation(
    db: AsyncSession, engine: Indexer, owner: UUID, chunk_id: UUID
) -> SourceChunk:
    stmt = candidates(engine, owner).where(DocumentChunk.id == chunk_id)
    row = (
        (
            await db.execute(
                stmt.with_only_columns(
                    *(col for col in stmt.selected_columns if col.key != "embedding")
                )
            )
        )
        .mappings()
        .first()
    )
    if not row:
        raise unavailable()
    return SourceChunk.model_validate(row)
