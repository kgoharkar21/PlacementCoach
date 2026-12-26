"""Persist the registry with the source. Lease work, then atomically replace a complete index."""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4

from sqlalchemy import delete, insert, select, update
from sqlalchemy.dialects.postgresql import insert as upsert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.core.errors import PublicError
from app.models import Document, DocumentChunk, IndexState, Resume, ResumeVersion
from app.rag.chunking import Page, Span, split
from app.rag.providers import Providers, invoke, vectors
from app.rag.sources import document, eligible, source_pages, unavailable
from app.schemas.rag import Status


class Indexer:
    def __init__(
        self,
        cfg: Settings,
        providers: Providers,
        sessions: async_sessionmaker[AsyncSession],
    ):
        self.cfg = cfg
        self.providers = providers
        self.sessions = sessions
        self.slots = asyncio.Semaphore(2)
        embed = providers.embedding
        self.model = embed.model_id if embed else "disabled"
        self.dim = cfg.rag_dimensions
        if embed and embed.dimensions != self.dim:
            raise ValueError("Embedding provider dimension mismatch")
        self.version = f"page-v1:{cfg.rag_chunk_chars}:{cfg.rag_overlap}"

    def compatible(self, row: Document) -> bool:
        return (row.embedding_model, row.dimensions, row.ingestion_version) == (
            self.model,
            self.dim,
            self.version,
        )

    def status(self, row: Document) -> Status:
        if row.source_version_id is None:
            raise unavailable()
        state: IndexState | Literal["reindex_required"] = row.status
        if state == "indexed" and not self.compatible(row):
            state = "reindex_required"
        if (
            state == "indexing"
            and row.lease_until
            and row.lease_until <= datetime.now(UTC)
        ):
            state = "failed"
        return Status(
            document_id=row.id,
            source_version_id=row.source_version_id,
            status=state,
            error_code="lease_expired"
            if state != row.status and state == "failed"
            else row.error_code,
            chunk_count=row.chunk_count,
            embedding_model=row.embedding_model,
            dimensions=row.dimensions,
            indexed_at=row.indexed_at,
        )

    def registry_values(self, owner: UUID, vid: UUID, content_hash: str) -> dict:
        return {
            "id": uuid4(),
            "user_id": owner,
            "source_type": "resume",
            "source_version_id": vid,
            "content_hash": content_hash,
            "ingestion_version": self.version,
            "embedding_model": self.model,
            "dimensions": self.dim,
            "chunk_count": 0,
            "status": "pending" if self.providers.embedding else "blocked",
            "error_code": None if self.providers.embedding else "embedding_unavailable",
        }

    async def register(
        self, db: AsyncSession, owner: UUID, vid: UUID, content_hash: str
    ) -> Document:
        # The caller has selected this eligible version through an owner-scoped read.
        await db.execute(
            upsert(Document)
            .values(**self.registry_values(owner, vid, content_hash))
            .on_conflict_do_nothing(constraint="uq_document_source")
        )
        row = await db.scalar(
            select(Document).where(
                Document.user_id == owner,
                Document.source_type == "resume",
                Document.source_version_id == vid,
            )
        )
        if not row:
            raise unavailable()
        # Reconfirming structured edits leaves the PDF fingerprint unchanged.
        if row.content_hash != content_hash:
            row.status = "pending" if self.providers.embedding else "blocked"
            row.content_hash = content_hash
            row.attempt = None
            row.lease_until = None
            row.error_code = (
                None if self.providers.embedding else "embedding_unavailable"
            )
        return row

    async def backfill(
        self, db: AsyncSession, owner: UUID, cursor: UUID | None, limit: int
    ) -> tuple[list[Document], UUID | None]:
        stmt = (
            select(ResumeVersion.id, Document)
            .join(Resume)
            .outerjoin(
                Document,
                (Document.source_version_id == ResumeVersion.id)
                & (Document.user_id == owner)
                & (Document.source_type == "resume"),
            )
            .where(*eligible(owner))
            .order_by(ResumeVersion.id)
            .limit(limit + 1)
        )
        if cursor:
            stmt = stmt.where(ResumeVersion.id > cursor)
        rows = (await db.execute(stmt)).all()
        ids = [vid for vid, doc in rows[:limit] if not doc]
        if ids:
            sources = await db.execute(
                select(ResumeVersion.id, ResumeVersion.pages)
                .join(Resume)
                .where(*eligible(owner), ResumeVersion.id.in_(ids))
            )
            values = [
                self.registry_values(owner, vid, source_pages(pages)[1])
                for vid, pages in sources
            ]
            if values:
                await db.execute(
                    upsert(Document)
                    .values(values)
                    .on_conflict_do_nothing(constraint="uq_document_source")
                )
            rows = (await db.execute(stmt)).all()
        next_cursor = rows[limit - 1][0] if len(rows) > limit else None
        return [doc for _, doc in rows[:limit] if doc], next_cursor

    def needs_work(self, row: Document, reindex: bool = False) -> bool:
        state = self.status(row).status
        return bool(self.providers.embedding) and (
            state in ("failed", "pending", "blocked")
            or (reindex and state == "reindex_required")
        )

    async def build(
        self, did: UUID, pages: list[Page]
    ) -> tuple[list[Span], list[list[float]]]:
        provider = self.providers.embedding
        if provider is None:
            raise PublicError(
                503, "embedding_unavailable", "Embeddings are unavailable."
            )
        spans = await invoke(
            split,
            did,
            pages,
            self.cfg.rag_chunk_chars,
            self.cfg.rag_overlap,
            getattr(provider, "prefix_length", None),
        )
        if not spans or len(spans) > 2048:
            raise PublicError(
                422, "chunk_limit", "No eligible chunks or document too large."
            )
        embeddings = []
        for offset in range(0, len(spans), 16):
            texts = [s.text for s in spans[offset : offset + 16]]
            embeddings.extend(
                vectors(
                    await invoke(provider.embed_documents, texts), len(texts), self.dim
                )
            )
        return spans, embeddings

    async def run(self, owner: UUID, did: UUID, reindex: bool = False) -> None:
        async with self.slots, self.sessions() as db:
            token = uuid4()
            try:
                row = await document(db, owner, did, lock=True)
                if not self.needs_work(row, reindex):
                    return
                raw = await db.scalar(
                    select(ResumeVersion.pages)
                    .join(Resume)
                    .where(*eligible(owner), ResumeVersion.id == row.source_version_id)
                )
                if not raw:
                    raise unavailable()
                row.status = "indexing"
                row.attempt = token
                row.lease_until = datetime.now(UTC) + timedelta(minutes=4)
                row.error_code = None
                await db.commit()
                pages, fingerprint = source_pages(raw)
                async with asyncio.timeout(180):
                    spans, embeddings = await self.build(did, pages)
                row = await document(db, owner, did, lock=True)
                if row.attempt != token:
                    return
                await db.execute(
                    delete(DocumentChunk).where(
                        DocumentChunk.document_id == did, DocumentChunk.user_id == owner
                    )
                )
                row.embedding_model = self.model
                row.dimensions = self.dim
                row.content_hash = fingerprint
                row.ingestion_version = self.version
                row.chunk_count = len(spans)
                row.indexed_at = datetime.now(UTC)
                row.status = "indexed"
                row.attempt = row.lease_until = None
                await db.flush()
                await self.save_chunks(db, owner, did, spans, embeddings)
                await db.commit()
            except (PublicError, TimeoutError, SQLAlchemyError, ValueError) as exc:
                await db.rollback()
                code = exc.code if isinstance(exc, PublicError) else "ingestion_failed"
                await db.execute(
                    update(Document)
                    .where(
                        Document.user_id == owner,
                        Document.id == did,
                        Document.attempt == token,
                    )
                    .values(
                        status="failed", error_code=code, attempt=None, lease_until=None
                    )
                )
                await db.commit()

    async def save_chunks(
        self,
        db: AsyncSession,
        owner: UUID,
        did: UUID,
        spans: list[Span],
        embeddings: list[list[float]],
    ) -> None:
        await db.execute(
            insert(DocumentChunk),
            [
                {
                    "id": s.id,
                    "user_id": owner,
                    "document_id": did,
                    "chunk_index": s.index,
                    "page_number": s.page_number,
                    "section": s.section,
                    "start_offset": s.start,
                    "end_offset": s.end,
                    "content": s.text,
                    "content_hash": s.digest,
                    "embedding_model": self.model,
                    "dimensions": self.dim,
                    "embedding": v,
                }
                for s, v in zip(spans, embeddings, strict=True)
            ],
            execution_options={"render_nulls": True},
        )
