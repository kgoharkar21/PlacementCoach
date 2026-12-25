"""Owner-scoped jobs and report storage. Omit report JSON from all lists and status reads."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.core.errors import PublicError
from app.models import Document, DocumentChunk, Resume, ResumeVersion, StudentProfile
from app.models import JobDescription as JD
from app.models import JobMatch as Match
from app.rag.ingest import Indexer
from app.rag.retrieval import candidates
from app.rag.sources import visible
from app.schemas.jobs import Analysis, Gap, Job, Listing, Report, Run, Snapshot, Summary
from app.schemas.rag import Citation
from app.services.matching import mark_gap, quoted, snapshot
from sqlalchemy import Select, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import undefer

PAGE = 10


def missing() -> PublicError:
    return PublicError(404, "job_unavailable", "Job or report unavailable.")


def stale() -> PublicError:
    return PublicError(
        409, "stale_input", "The selection changed. Reload and review your inputs."
    )


async def job(
    db: AsyncSession, owner: UUID, jid: UUID, *, lock: bool = False, trash: bool = False
) -> JD:
    stmt = select(JD).where(JD.id == jid, JD.user_id == owner)
    row = await db.scalar(stmt.with_for_update() if lock else stmt)
    if not row or bool(row.deleted_at) != trash:
        raise missing()
    return row


def runs(owner: UUID) -> Select:
    return (
        select(Match)
        .join(JD, JD.id == Match.job_id)
        .join(ResumeVersion, ResumeVersion.id == Match.resume_version_id)
        .join(Resume, Resume.id == Match.resume_id)
        .where(
            Match.user_id == owner,
            JD.user_id == owner,
            JD.deleted_at.is_(None),
            ResumeVersion.user_id == owner,
            Resume.user_id == owner,
            ResumeVersion.resume_id == Resume.id,
            ResumeVersion.deleted_at.is_(None),
            Resume.deleted_at.is_(None),
        )
        .order_by(Match.created_at.desc(), Match.id)
    )


async def expire(db: AsyncSession, owner: UUID) -> None:
    await db.execute(
        update(Match)
        .where(
            Match.user_id == owner,
            Match.completed_at.is_(None),
            Match.created_at < datetime.now(UTC) - timedelta(seconds=180),
        )
        .values(status="failed", error_code="interrupted", completed_at=func.now())
    )
    await db.commit()


async def listing(
    db: AsyncSession, owner: UUID, page: int, trash: bool
) -> Listing[Summary]:
    stmt = (
        select(JD.id, JD.role, JD.company, JD.location, JD.revision, JD.created_at)
        .where(
            JD.user_id == owner,
            JD.deleted_at.is_not(None) if trash else JD.deleted_at.is_(None),
        )
        .order_by(JD.created_at.desc(), JD.id)
        .limit(PAGE + 1)
        .offset((page - 1) * PAGE)
    )
    rows = (await db.execute(stmt)).mappings().all()
    items = [Summary.model_validate(row) for row in rows[:PAGE]]
    if items and not trash:
        ids = [item.id for item in items]
        latest = (
            runs(owner)
            .where(Match.job_id.in_(ids))
            .order_by(None)
            .distinct(Match.job_id)
            .order_by(Match.job_id, Match.created_at.desc(), Match.id)
        )
        recent = {r.job_id: Run.model_validate(r) for r in await db.scalars(latest)}
        for item in items:
            item.latest = recent.get(item.id)
    return Listing[Summary](items=items, more=len(rows) > PAGE)


async def history(db: AsyncSession, owner: UUID, jid: UUID, page: int) -> Listing[Run]:
    await job(db, owner, jid)
    rows = (
        await db.scalars(
            runs(owner)
            .where(Match.job_id == jid)
            .limit(PAGE + 1)
            .offset((page - 1) * PAGE)
        )
    ).all()
    return Listing[Run](
        items=[Run.model_validate(r) for r in rows[:PAGE]], more=len(rows) > PAGE
    )


async def run(
    db: AsyncSession, owner: UUID, jid: UUID, mid: UUID, *, full: bool = False
) -> Match:
    stmt = runs(owner).where(Match.job_id == jid, Match.id == mid)
    if full:
        stmt = stmt.options(undefer("*"))
    row = await db.scalar(stmt)
    if not row:
        raise missing()
    return row


async def source(
    db: AsyncSession, owner: UUID, body: Analysis, engine: Indexer
) -> tuple[ResumeVersion, Snapshot]:
    row = (
        await db.execute(
            select(ResumeVersion, Document)
            .join_from(ResumeVersion, Resume)
            .join_from(
                ResumeVersion, Document, Document.source_version_id == ResumeVersion.id
            )
            .options(undefer(ResumeVersion.parsed), undefer(ResumeVersion.corrections))
            .where(
                *visible(owner),
                Resume.id == body.resume_id,
                ResumeVersion.id == body.resume_version_id,
            )
        )
    ).first()
    if not row:
        raise missing()
    version, document = row
    if engine.status(document).status != "indexed":
        raise PublicError(
            409,
            "index_pending",
            "Confirm a readable version and wait for indexing before retrying.",
        )
    profile = None
    if body.confirmed_profile_at:
        profile = await db.scalar(
            select(StudentProfile).where(
                StudentProfile.user_id == owner,
                StudentProfile.updated_at == body.confirmed_profile_at,
            )
        )
        if not profile:
            raise stale()
    return version, snapshot(version, profile)


async def save_run(db: AsyncSession, row: Match) -> Run:
    db.add(row)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise stale() from None
    return Run.model_validate(row)


async def queue(
    db: AsyncSession, engine: Indexer, owner: UUID, jid: UUID, body: Analysis
) -> tuple[Run, bool]:
    await expire(db, owner)
    # Serialize starts even when the same student submits different JDs concurrently.
    await db.scalar(
        select(StudentProfile.user_id)
        .where(StudentProfile.user_id == owner)
        .with_for_update()
    )
    jd = await job(db, owner, jid, lock=True)
    old = await db.scalar(
        runs(owner)
        .where(Match.job_id == jid, Match.request_id == body.request_id)
        .options(undefer(Match.facts))
    )
    if old:
        if old.analysis_version != "jd-v1":
            raise stale()
        if (
            old.resume_id,
            old.resume_version_id,
            old.revision,
            Snapshot.model_validate(old.facts).profile_updated_at,
        ) != (
            body.resume_id,
            body.resume_version_id,
            body.revision,
            body.confirmed_profile_at,
        ):
            raise stale()
        return Run.model_validate(old), False
    if jd.revision != body.revision:
        raise stale()
    if await db.scalar(
        select(Match.id)
        .where(Match.user_id == owner, Match.completed_at.is_(None))
        .limit(1)
    ):
        raise PublicError(
            409,
            "already_running",
            "An analysis is already running. Check Saved jobs before starting another.",
        )
    version, facts = await source(db, owner, body, engine)
    row = Match(
        user_id=owner,
        job_id=jid,
        revision=jd.revision,
        request_id=body.request_id,
        resume_id=version.resume_id,
        resume_version_id=version.id,
        filename=version.filename,
        version_number=version.number,
        jd_snapshot=Job.model_validate(jd).model_dump(mode="json"),
        facts=facts.model_dump(mode="json"),
        status="queued",
    )
    return await save_run(db, row), True


async def verify(
    db: AsyncSession,
    engine: Indexer,
    owner: UUID,
    row: Match,
    report: Report,
    *,
    saving: bool,
) -> None:
    """Validate all references in a single round trip. Suppress revoked page links on history reads."""
    facts = Snapshot.model_validate(row.facts)
    known = {entry.key: entry for entry in facts.entries}
    refs = [e for f in report.findings for e in f.evidence]
    for e in refs:
        if e.key not in known or known[e.key].model_dump() != e.model_dump(
            exclude={"citation"}
        ):
            raise stale()
    ids = {e.citation.chunk_id for e in refs if e.citation}
    if not ids:
        return
    stmt = candidates(engine, owner).where(
        Resume.id == row.resume_id,
        ResumeVersion.id == row.resume_version_id,
        DocumentChunk.id.in_(ids),
    )
    valid = {
        r["chunk_id"]: r
        for r in (
            await db.execute(
                stmt.with_only_columns(
                    *(col for col in stmt.selected_columns if col.key != "embedding")
                )
            )
        ).mappings()
    }
    for e in refs:
        if e.citation:
            hit = valid.get(e.citation.chunk_id)
            if (
                not hit
                or e.origin != "confirmed extraction"
                or not quoted(e.text, hit["text"])
                or Citation.model_validate(hit) != e.citation
            ):
                if saving:
                    raise stale()
                e.citation = None


async def clarify(
    db: AsyncSession, engine: Indexer, owner: UUID, jid: UUID, mid: UUID, body: Gap
) -> Run:
    await job(db, owner, jid, lock=True)
    row = await run(db, owner, jid, mid, full=True)
    if row.status != "completed":
        raise stale()
    old = await db.scalar(
        runs(owner).where(Match.request_id == body.request_id, Match.job_id == jid)
    )
    if old:
        if old.analysis_version != "jd-v1-confirmation":
            raise stale()
        prior = await run(db, owner, jid, old.id, full=True)
        if not any(
            f.requirement.id == body.requirement_id and f.classification == "missing"
            for f in Report.model_validate(prior.result).findings
        ):
            raise stale()
        return Run.model_validate(old)
    try:
        report = mark_gap(Report.model_validate(row.result), body.requirement_id)
    except ValueError:
        raise stale() from None
    await verify(db, engine, owner, row, report, saving=False)
    new = Match(
        user_id=owner,
        job_id=jid,
        revision=row.revision,
        request_id=body.request_id,
        resume_id=row.resume_id,
        resume_version_id=row.resume_version_id,
        filename=row.filename,
        version_number=row.version_number,
        jd_snapshot=row.jd_snapshot,
        facts=row.facts,
        analysis_version="jd-v1-confirmation",
        status="completed",
        completed_at=datetime.now(UTC),
        result=report.model_dump(mode="json"),
    )
    return await save_run(db, new)
