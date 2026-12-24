"""Current source adapter and the shared authorization predicate for all read paths."""

import json
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import PublicError
from app.models import Document, Resume, ResumeVersion
from app.rag.chunking import Page, digest
from app.services.resume_parser import normalize


def eligible(owner: UUID) -> tuple:
    return (
        ResumeVersion.user_id == owner,
        Resume.user_id == owner,
        Resume.deleted_at.is_(None),
        ResumeVersion.deleted_at.is_(None),
        ResumeVersion.status == "ready",
        ResumeVersion.confirmed_at.is_not(None),
    )


def visible(owner: UUID) -> tuple:
    return (
        *eligible(owner),
        Document.user_id == owner,
        Document.source_type == "resume",
    )


def unavailable() -> PublicError:
    return PublicError(404, "document_missing", "Document unavailable.")


def source_pages(rows: list[dict]) -> tuple[list[Page], str]:
    pages = [
        Page(
            row["normalized"] if "normalized" in row else normalize(row["text"]),
            row.get("page"),
        )
        for row in rows
    ]
    key = json.dumps([(p.number, p.text) for p in pages], ensure_ascii=False)
    return pages, digest(key)


async def document(
    db: AsyncSession, owner: UUID, document_id: UUID, *, lock: bool = False
) -> Document:
    stmt = (
        select(Document)
        .join(ResumeVersion, ResumeVersion.id == Document.source_version_id)
        .join(Resume)
        .where(*visible(owner), Document.id == document_id)
    )
    if lock:
        stmt = stmt.with_for_update(of=Document).execution_options(
            populate_existing=True
        )
    row = await db.scalar(stmt)
    if not row:
        raise unavailable()
    return row
