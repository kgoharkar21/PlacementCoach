"""All lookups include the owner and the visibility of the match's exact source."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.core.errors import PublicError
from app.models import Document, ResumeQuiz, ResumeUnlock, ResumeVersion, StudentProfile
from app.models import JobMatch as Match
from app.models import QuizAttempt as Attempt
from app.models import TailoredResume as Version
from app.rag.ingest import Indexer
from app.repositories import jobs
from app.schemas.jobs import Job, Report, Snapshot
from app.schemas.resume import ResumeData
from app.schemas.tailor import (
    Answer,
    Content,
    Entry,
    Feedback,
    Preview,
    Quiz,
    Result,
    Run,
    Source,
    Start,
    Submit,
)
from app.services import matching, quiz, tailor
from pydantic import ValidationError
from sqlalchemy import Row, Select, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import undefer


def missing() -> PublicError:
    return PublicError(404, "tailor_missing", "Resume or report unavailable.")


def changed() -> PublicError:
    return PublicError(
        409, "review_changed", "Confirm the selected resume and run Job Matcher again."
    )


def visible(owner: UUID) -> Select:
    return jobs.runs(owner).select_from(Match).where(Match.status == "completed")


def source_columns() -> tuple:
    return (
        Match.id.label("match_id"),
        Match.job_id,
        Match.resume_id,
        Match.resume_version_id,
        Match.version_number,
        Match.filename,
        Match.revision,
        Match.created_at,
        Match.result["overview"]["role"].astext.label("role"),
        Match.result["overview"]["company"].astext.label("company"),
    )


def sources(owner: UUID, rid: UUID, match: UUID | None = None) -> Select:
    stmt = (
        visible(owner)
        .where(Match.resume_id == rid)
        .with_only_columns(*source_columns())
    )
    return stmt.where(Match.id == match) if match else stmt


def versions(owner: UUID) -> Select:
    return (
        visible(owner)
        .join(Version, Version.match_id == Match.id)
        .where(Version.user_id == owner)
        .order_by(None)
        .order_by(Version.created_at.desc(), Version.id)
    )


def entry(row: Row) -> Entry:
    version_row = row[0]
    return Entry(
        **Run.model_validate(version_row).model_dump(),
        source=Source.model_validate({k: row._mapping[k] for k in Source.model_fields}),
        edits=version_row.edits,
    )


async def history(db: AsyncSession, owner: UUID, page: int) -> list[Entry]:
    stmt = versions(owner).with_only_columns(Version, *source_columns())
    rows = (await db.execute(stmt.limit(11).offset((page - 1) * 10))).all()
    return [entry(r) for r in rows]


async def version(
    db: AsyncSession,
    owner: UUID,
    vid: UUID,
    *,
    lock: bool = False,
    export: bool = False,
    ready: bool = True,
) -> Version:
    stmt = versions(owner).where(Version.id == vid).with_only_columns(Version)
    if ready:
        stmt = stmt.where(Version.stage == "ready")
    if lock:
        stmt = stmt.with_for_update(of=Version)
    if export:
        stmt = stmt.options(undefer(Version.exports))
    row = await db.scalar(stmt)
    if not row:
        raise missing()
    return row


async def expire(db: AsyncSession, owner: UUID) -> None:
    await db.execute(
        update(Version)
        .where(
            Version.user_id == owner,
            Version.completed_at.is_(None),
            Version.created_at < datetime.now(UTC) - timedelta(minutes=4),
        )
        .values(stage="failed", error_code="expired", completed_at=func.now())
    )
    await db.commit()


async def queue(db: AsyncSession, owner: UUID, body: Start) -> tuple[Run, bool]:
    await expire(db, owner)
    await db.scalar(
        select(StudentProfile.user_id)
        .where(StudentProfile.user_id == owner)
        .with_for_update()
    )
    scope = visible(owner).where(
        Match.id == body.match_id,
        Match.job_id == body.job_id,
        Match.resume_id == body.resume_id,
        Match.resume_version_id == body.resume_version_id,
    )
    source = (
        await db.execute(
            scope.with_only_columns(
                Match.facts["confirmed_at"].astext,
                ResumeVersion.confirmed_at,
                ResumeVersion.status,
            )
        )
    ).first()
    if not source:
        raise missing()
    edits = body.edits.model_dump(mode="json")
    old = await db.scalar(
        select(Version).where(
            Version.user_id == owner, Version.request_id == body.request_id
        )
    )
    if old:
        if (old.match_id, old.parent_id, old.edits) != (
            body.match_id,
            body.parent_id,
            edits,
        ):
            raise jobs.stale()
        return Run.model_validate(old), False
    if (
        source[2] != "ready"
        or not source[1]
        or datetime.fromisoformat(source[0]) != source[1]
    ):
        raise changed()
    if body.parent_id:
        parent = await version(db, owner, body.parent_id)
        if parent.match_id != body.match_id:
            raise missing()
    if await db.scalar(
        select(Version.id)
        .where(Version.user_id == owner, Version.completed_at.is_(None))
        .limit(1)
    ):
        raise PublicError(
            409,
            "generating",
            "A resume is already being generated. Check your versions.",
        )
    row = Version(
        match_id=body.match_id,
        user_id=owner,
        request_id=body.request_id,
        parent_id=body.parent_id,
        edits=edits,
    )
    db.add(row)
    await db.commit()
    return Run.model_validate(row), True


async def stage(
    db: AsyncSession, owner: UUID, run: Run, name: str, code: str | None = None
) -> None:
    stmt = update(Version).where(
        Version.user_id == owner,
        Version.match_id == run.match_id,
        Version.id == run.id,
        Version.completed_at.is_(None),
    )
    if name == "analyzing":
        stmt = stmt.where(Version.stage == "queued")
    if not await db.scalar(
        stmt.values(
            stage=name,
            error_code=code,
            completed_at=datetime.now(UTC) if code else None,
        ).returning(Version.id)
    ):
        raise jobs.stale()
    await db.commit()


def indexed_match(owner: UUID, mid: UUID) -> Select:
    return (
        visible(owner)
        .where(Match.id == mid)
        .join(
            Document,
            (Document.source_version_id == Match.resume_version_id)
            & (Document.user_id == owner)
            & (Document.source_type == "resume")
            & (Document.status == "indexed"),
        )
    )


async def inputs(
    db: AsyncSession, engine: Indexer, owner: UUID, mid: UUID
) -> tuple[Report, Snapshot, ResumeData, ResumeData, dict, datetime]:
    stmt = (
        indexed_match(owner, mid)
        .add_columns(ResumeVersion, Document)
        .options(
            undefer(Match.facts),
            undefer(Match.result),
            undefer(Match.jd_snapshot),
            undefer(ResumeVersion.parsed),
            undefer(ResumeVersion.corrections),
            undefer(ResumeVersion.extraction),
        )
    )
    row = (await db.execute(stmt)).first()
    if not row:
        raise missing()
    match, source, doc = row
    snapshot = Snapshot.model_validate(match.facts)
    job = Job.model_validate(match.jd_snapshot)
    report = Report.model_validate(match.result)
    if (
        source.status != "ready"
        or source.confirmed_at != snapshot.confirmed_at
        or not doc.indexed_at
        or not engine.compatible(doc)
        or source.number != match.version_number
        or matching.snapshot(source, None).entries
        != [e for e in snapshot.entries if e.origin != "confirmed profile"]
        or job.id != match.job_id
        or job.revision != match.revision
        or any(
            r.source not in job.description_text or r.text not in r.source
            for r in report.overview.requirements
        )
    ):
        raise changed()
    await jobs.verify(db, engine, owner, match, report, saving=True)
    return (
        report,
        snapshot,
        ResumeData.model_validate(source.corrections or source.parsed),
        ResumeData.model_validate(source.parsed),
        source.extraction["evidence"],
        doc.indexed_at,
    )


async def publish(
    db: AsyncSession,
    owner: UUID,
    run: Run,
    content: Content,
    questions: Quiz,
    keys: list[quiz.Key],
    manifest: dict,
    indexed_at: datetime,
) -> None:
    # Lock the exact match and sources before assigning the next number and finalizing.
    confirmed = await db.scalar(
        indexed_match(owner, run.match_id)
        .where(Document.indexed_at == indexed_at, ResumeVersion.status == "ready")
        .with_only_columns(ResumeVersion.confirmed_at)
        .with_for_update()
    )
    if confirmed != content.confirmed_at:
        raise changed()
    row = await version(db, owner, run.id, ready=False, lock=True)
    if row.stage != "exporting":
        raise jobs.stale()
    previous = await db.scalar(
        select(func.max(Version.number)).where(
            Version.user_id == owner, Version.match_id == run.match_id
        )
    )
    row.number = (previous or 0) + 1
    row.content = content.model_dump(mode="json")
    row.content_hash = tailor.fingerprint(content)
    row.exports = manifest
    row.completed_at = datetime.now(UTC)
    row.stage = "ready"
    db.add(
        ResumeQuiz(
            version_id=row.id,
            user_id=owner,
            questions=questions.model_dump(mode="json")["questions"],
            answer_key=[k.model_dump(mode="json") for k in keys],
        )
    )
    await db.commit()


async def unlocked(db: AsyncSession, owner: UUID, vid: UUID) -> bool:
    stmt = (
        select(ResumeUnlock.attempt_id)
        .join(Attempt, Attempt.id == ResumeUnlock.attempt_id)
        .where(
            ResumeUnlock.version_id == vid,
            ResumeUnlock.user_id == owner,
            ResumeUnlock.passed.is_(True),
            Attempt.user_id == owner,
            Attempt.version_id == vid,
            Attempt.passed.is_(True),
            Attempt.score.in_((4, 5)),
        )
    )
    return bool(await db.scalar(stmt))


async def preview(db: AsyncSession, owner: UUID, vid: UUID) -> Preview:
    stmt = (
        versions(owner)
        .with_only_columns(Version, *source_columns())
        .where(Version.id == vid, Version.stage == "ready")
        .options(undefer(Version.content))
    )
    result_row = (await db.execute(stmt)).first()
    if not result_row:
        raise missing()
    row = result_row[0]
    content = Content.model_validate(row.content)
    if not row.content_hash or tailor.fingerprint(content) != row.content_hash:
        raise changed()
    return Preview(
        run=entry(result_row),
        content=content,
        content_hash=row.content_hash,
        unlocked=await unlocked(db, owner, vid),
    )


async def questions(
    db: AsyncSession, owner: UUID, vid: UUID, *, private: bool = False
) -> ResumeQuiz:
    stmt = select(ResumeQuiz).where(
        ResumeQuiz.version_id == vid, ResumeQuiz.user_id == owner
    )
    row = await db.scalar(
        stmt.options(undefer(ResumeQuiz.answer_key)) if private else stmt
    )
    if not row:
        raise missing()
    return row


def attempts(owner: UUID, vid: UUID) -> Select:
    return (
        select(Attempt)
        .where(Attempt.user_id == owner, Attempt.version_id == vid)
        .order_by(Attempt.created_at.desc(), Attempt.id)
    )


def grade_stored(row: ResumeQuiz, answers: list[Answer]) -> tuple[int, list[Feedback]]:
    try:
        questions = Quiz.model_validate(row)
        keys = [quiz.Key.model_validate(k) for k in row.answer_key]
    except ValidationError:
        # Never send malformed private JSON or validation details to logs or clients.
        raise PublicError(
            503, "quiz_unavailable", "Quiz unavailable. Please try again."
        ) from None
    return quiz.grade(questions, keys, answers)


async def record(db: AsyncSession, owner: UUID, vid: UUID, body: Submit) -> Result:
    await version(db, owner, vid, lock=True)
    row = await questions(db, owner, vid, private=True)
    score, feedback = grade_stored(row, body.answers)
    answers = [a.model_dump(mode="json") for a in body.answers]
    old = await db.scalar(
        attempts(owner, vid)
        .where(Attempt.request_id == body.request_id)
        .options(undefer(Attempt.answers))
    )
    if old:
        if old.answers != answers:
            raise jobs.stale()
        item = old
    else:
        recent = await db.scalar(
            select(func.count())
            .select_from(Attempt)
            .where(
                Attempt.user_id == owner,
                Attempt.version_id == vid,
                Attempt.created_at > datetime.now(UTC) - timedelta(seconds=60),
            )
        )
        if recent is not None and recent >= 30:
            raise PublicError(429, "quiz_rate", "Wait a minute before trying again.")
        item = Attempt(
            version_id=vid,
            user_id=owner,
            request_id=body.request_id,
            answers=answers,
            score=score,
            passed=score >= 4,
        )
        db.add(item)
        await db.flush()
    grant = await unlocked(db, owner, vid)
    if not old and item.passed and not grant:
        db.add(ResumeUnlock(user_id=owner, version_id=vid, attempt_id=item.id))
        grant = True
    await db.commit()
    return Result(
        id=item.id,
        score=item.score,
        passed=item.passed,
        created_at=item.created_at,
        feedback=feedback,
        unlocked=grant,
    )


async def result(db: AsyncSession, owner: UUID, vid: UUID, aid: UUID) -> Result:
    await version(db, owner, vid)
    item = await db.scalar(
        attempts(owner, vid).where(Attempt.id == aid).options(undefer(Attempt.answers))
    )
    if not item:
        raise missing()
    q = await questions(db, owner, vid, private=True)
    _, feedback = grade_stored(
        q,
        [Answer.model_validate(a) for a in item.answers],
    )
    return Result(
        id=item.id,
        score=item.score,
        passed=item.passed,
        created_at=item.created_at,
        feedback=feedback,
        unlocked=await unlocked(db, owner, vid),
    )
