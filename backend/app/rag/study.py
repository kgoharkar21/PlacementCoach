"""Private study documents share the index, never the resume candidate set."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import Select, literal, select, union_all
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document, DocumentChunk, StudentProfile
from app.rag.chunking import Page, digest
from app.rag.grounding import INJECTION
from app.rag.ingest import Indexer
from app.rag.providers import invoke, vectors
from app.rag.retrieval import rank
from app.schemas.learning import Material, Reference
from app.services.gaps import invalid
from app.services.matching import terms


def scope(engine: Indexer, owner: UUID) -> tuple:
    return (
        Document.user_id == owner,
        Document.source_type == "study",
        Document.source_version_id.is_(None),
        Document.status == "indexed",
        Document.embedding_model == engine.model,
        Document.dimensions == engine.dim,
        Document.ingestion_version == engine.version,
    )


async def titles(db: AsyncSession, engine: Indexer, owner: UUID) -> list[str]:
    rows = await db.scalars(
        select(Document.study_title)
        .where(*scope(engine, owner))
        .order_by(Document.created_at.desc())
        .limit(20)
    )
    return [str(t) for t in rows]


async def index(db: AsyncSession, engine: Indexer, owner: UUID, m: Material) -> None:
    if not m.approved or INJECTION.search(m.title + " " + m.content):
        raise invalid(
            "Approve only study notes without embedded instructions to the assistant."
        )
    fingerprint = digest(m.content)
    if await db.scalar(
        select(Document.id).where(
            *scope(engine, owner), Document.content_hash == fingerprint
        )
    ):
        return
    await db.commit()
    did = uuid4()
    async with engine.slots:
        spans, embeddings = await engine.build(did, [Page(m.content, 1)])
    # Concurrent submissions may finish embedding at the same time.
    await db.scalar(
        select(StudentProfile.user_id)
        .where(StudentProfile.user_id == owner)
        .with_for_update()
    )
    if await db.scalar(
        select(Document.id).where(
            *scope(engine, owner), Document.content_hash == fingerprint
        )
    ):
        return
    db.add(
        Document(
            id=did,
            user_id=owner,
            source_type="study",
            study_title=m.title,
            content_hash=fingerprint,
            ingestion_version=engine.version,
            embedding_model=engine.model,
            dimensions=engine.dim,
            status="indexed",
            chunk_count=len(spans),
            indexed_at=datetime.now(UTC),
        )
    )
    await db.flush()
    await engine.save_chunks(db, owner, did, spans, embeddings)
    await db.commit()


def candidates(engine: Indexer, owner: UUID) -> Select:
    return (
        select(
            DocumentChunk.id.label("chunk_id"),
            Document.id.label("document_id"),
            Document.study_title.label("title"),
            DocumentChunk.content.label("excerpt"),
        )
        .select_from(DocumentChunk)
        .join(Document)
        .where(*scope(engine, owner), DocumentChunk.user_id == owner)
    )


def relevant(ref: Reference, skill: str) -> bool:
    return (
        not INJECTION.search(ref.title + " " + ref.excerpt)
        and f" {terms(skill)} " in f" {terms(ref.excerpt)} "
    )


async def retrieve(engine: Indexer, owner: UUID, skills: list[str]) -> dict[str, UUID]:
    embed = engine.providers.embedding
    if not embed or not skills:
        return {}
    async with engine.sessions() as db:
        if not await db.scalar(
            select(Document.id).where(*scope(engine, owner)).limit(1)
        ):
            return {}
    scoped = (
        candidates(engine, owner)
        .add_columns(DocumentChunk.embedding)
        .cte("study")
        .prefix_with("MATERIALIZED")
    )
    results: dict[str, UUID] = {}
    for start in range(0, len(skills), 16):
        batch = skills[start : start + 16]
        encoded = vectors(
            await invoke(embed.embed_documents, batch), len(batch), engine.dim
        )
        branches = [
            rank(engine, scoped, v, k=3).add_columns(literal(i).label("slot"))
            for i, v in enumerate(encoded)
        ]
        async with engine.sessions() as db:
            rows = (await db.execute(union_all(*branches))).mappings().all()
        for row in sorted(rows, key=lambda r: (-r["score"], r["chunk_id"])):
            skill = batch[row["slot"]]
            ref = Reference(**{k: row[k] for k in Reference.model_fields})
            if relevant(ref, skill):
                results.setdefault(skill, ref.chunk_id)
    return results


async def citations(
    db: AsyncSession, engine: Indexer, owner: UUID, ids: set[UUID]
) -> dict[UUID, Reference]:
    if not ids:
        return {}
    rows = await db.execute(candidates(engine, owner).where(DocumentChunk.id.in_(ids)))
    return {r["chunk_id"]: Reference.model_validate(r) for r in rows.mappings()}
