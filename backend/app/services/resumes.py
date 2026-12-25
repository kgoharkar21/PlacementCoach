from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi import Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import undefer
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from app.core.errors import PublicError
from app.models import Resume, ResumeVersion
from app.schemas.resume import Detail, Library, PageText, ResumeSummary, Review, Version
from app.services.resume_files import (
    display_name,
    parse_fields,
    read_source,
    save_source,
)
from app.services.resume_parser import SectionExtractor


def missing() -> PublicError:
    return PublicError(404, "resume_missing", "Resume or version unavailable.")


async def parent(
    db: AsyncSession, owner: UUID, rid: UUID, *, trash: bool = False, lock: bool = False
) -> Resume:
    stmt = select(Resume).where(Resume.id == rid, Resume.user_id == owner)
    if lock:
        stmt = stmt.with_for_update()
    row = await db.scalar(stmt)
    if row is None or (row.deleted_at is not None) != trash:
        raise missing()
    return row


async def version(
    db: AsyncSession,
    owner: UUID,
    rid: UUID,
    vid: UUID,
    *,
    full: bool = False,
    trash: bool = False,
    lock: bool = False,
) -> ResumeVersion:
    stmt = (
        select(ResumeVersion)
        .join(Resume)
        .where(
            ResumeVersion.id == vid,
            ResumeVersion.resume_id == rid,
            ResumeVersion.user_id == owner,
            Resume.user_id == owner,
            Resume.deleted_at.is_(None),
        )
    )
    if full:
        stmt = stmt.options(undefer("*"))
    if lock:
        stmt = stmt.with_for_update()
    row = await db.scalar(stmt)
    if row is None or (row.deleted_at is not None) != trash:
        raise missing()
    return row


async def library(
    db: AsyncSession,
    owner: UUID,
    page: int,
    page_size: int,
    trash: bool,
) -> Library:
    # Find the active head of each parent without fetching JSON, PDF content or history.
    heads = (
        select(
            ResumeVersion.resume_id,
            func.max(ResumeVersion.number).label("latest"),
            func.count().label("total"),
        )
        .where(ResumeVersion.user_id == owner, ResumeVersion.deleted_at.is_(None))
        .group_by(ResumeVersion.resume_id)
        .subquery()
    )
    scope = [
        Resume.user_id == owner,
        Resume.deleted_at.is_not(None) if trash else Resume.deleted_at.is_(None),
    ]
    total = await db.scalar(select(func.count()).select_from(Resume).where(*scope))
    stmt = (
        select(Resume, ResumeVersion, heads.c.total)
        .join_from(Resume, heads, heads.c.resume_id == Resume.id)
        .join_from(Resume, ResumeVersion)
        .where(*scope, ResumeVersion.number == heads.c.latest)
        .order_by(Resume.created_at.desc(), Resume.id)
        .limit(page_size)
        .offset((page - 1) * page_size)
    )
    rows = (await db.execute(stmt)).all()
    items = [
        ResumeSummary(
            id=r.id,
            created_at=r.created_at,
            deleted_at=r.deleted_at,
            version_count=count,
            latest=Version.model_validate(v),
        )
        for r, v, count in rows
    ]
    return Library(
        items=items,
        page=page,
        page_size=page_size,
        total=total or 0,
    )


async def receive_pdf(request: Request, key: UUID) -> tuple[str, int, list[PageText]]:
    config = request.app.state.settings
    store = request.app.state.files
    length = request.headers.get("content-length", "")
    if not length.isdecimal() or len(length) > 12:
        raise PublicError(411, "length_required", "Upload a file with a known size.")
    if int(length) > config.resume_max_bytes + 8192:
        raise PublicError(413, "file_too_large", "This PDF exceeds the size limit.")
    if (
        not request.headers.get("content-type", "")
        .lower()
        .startswith("multipart/form-data")
    ):
        raise PublicError(415, "invalid_upload", "Choose a PDF to upload.")
    saved = False
    try:
        async with request.form(max_files=1, max_fields=0, max_part_size=8192) as form:
            uploaded = form.get("file")
            if not isinstance(uploaded, UploadFile) or len(form) != 1:
                raise PublicError(422, "invalid_upload", "Choose one PDF file.")
            name = display_name(uploaded.filename or "", uploaded.content_type)
            if (uploaded.size or 0) > config.resume_max_bytes:
                raise PublicError(
                    413, "file_too_large", "This PDF exceeds the size limit."
                )
            size = await run_in_threadpool(
                save_source, store, key, uploaded.file, config
            )
            saved = True
        pages = await run_in_threadpool(read_source, store, key, config)
        return name, size, pages
    except BaseException:
        if saved:
            await run_in_threadpool(store.discard_incomplete, key)
        raise


async def create_version(
    request: Request, db: AsyncSession, owner: UUID, rid: UUID | None
) -> Version:
    store = request.app.state.files
    if rid:
        await parent(db, owner, rid)
    # Release the authentication connection while reading and parsing the PDF.
    await db.commit()
    key = uuid4()
    saved = False
    try:
        async with request.app.state.pdf_slots:
            name, size, pages = await receive_pdf(request, key)
            saved = True
            extraction = await run_in_threadpool(
                parse_fields, pages, SectionExtractor()
            )
        if rid:
            resume = await parent(db, owner, rid, lock=True)
        else:
            resume = Resume(id=uuid4(), user_id=owner, last_number=0)
            db.add(resume)
            await db.flush()
        resume.last_number += 1
        row = ResumeVersion(
            user_id=owner,
            resume_id=resume.id,
            number=resume.last_number,
            filename=name,
            storage_id=key,
            size_bytes=size,
            content_type="application/pdf",
            pages=[p.model_dump() for p in pages],
            **extraction,
        )
        db.add(row)
        await db.flush()
        result = Version.model_validate(row)
        await db.commit()
        saved = False
        return result
    except ValueError:
        raise PublicError(
            422, "invalid_upload", "Check the file and upload format."
        ) from None
    finally:
        if saved:
            await run_in_threadpool(store.discard_incomplete, key)


async def review_version(
    db: AsyncSession, owner: UUID, rid: UUID, vid: UUID, review: Review | None
) -> Detail:
    row = await version(db, owner, rid, vid, full=True, lock=True)
    if review is None:
        if row.status != "failed" or row.corrections is not None:
            raise PublicError(
                409, "already_parsed", "Only failed extraction can be retried."
            )
        pages = [PageText.model_validate(page) for page in row.pages]
        fields = await run_in_threadpool(parse_fields, pages, SectionExtractor())
        row.parsed, row.extraction, row.status = (
            fields["parsed"],
            fields["extraction"],
            fields["status"],
        )
    else:
        now = datetime.now(UTC)
        data = review.data.model_dump()
        if review.confirm and not any(data.values()):
            raise PublicError(
                422, "empty_resume", "Add verified details before confirming."
            )
        if data != (row.corrections if row.corrections is not None else row.parsed):
            row.corrections = data
            row.corrected_at = now
        row.confirmed_at = now if review.confirm else None
        row.status = (
            "ready"
            if review.confirm and not row.extraction["insufficient_text"]
            else "needs_review"
        )
    return Detail.model_validate(row)


async def change_trash(
    db: AsyncSession, owner: UUID, rid: UUID, vid: UUID | None, restore: bool
) -> None:
    resume = await parent(db, owner, rid, trash=restore and vid is None, lock=True)
    value = None if restore else datetime.now(UTC)
    if vid:
        row = await version(db, owner, rid, vid, trash=restore)
        if not restore:
            another = await db.scalar(
                select(ResumeVersion.id)
                .where(
                    ResumeVersion.resume_id == rid,
                    ResumeVersion.user_id == owner,
                    ResumeVersion.id != vid,
                    ResumeVersion.deleted_at.is_(None),
                )
                .limit(1)
            )
            if not another:
                raise PublicError(
                    409,
                    "last_version",
                    "Move the entire resume to trash to remove its final version.",
                )
        row.deleted_at = value
    else:
        resume.deleted_at = value
    await db.commit()
