"""Owner-scoped interview state transitions. Never hold a connection during inference."""

import json
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from uuid import UUID, uuid4

from app.core.errors import PublicError
from app.core.operations import run_event
from app.models import Document, JobMatch, ResumeVersion, StudentProfile
from app.models import InterviewAnswer as Answer
from app.models import InterviewSession as Interview
from app.rag.ingest import Indexer
from app.repositories import learning, tailor
from app.schemas.interviews import (
    Planned,
    Run,
    SessionView,
    Settings,
    Start,
    Stats,
    Submit,
    Transition,
)
from app.services import gaps
from app.services import interview_feedback as grading
from app.services import interview_questions as writer
from app.services.matching import criteria, terms
from sqlalchemy import DateTime, Select, cast, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import undefer

ACTIVE = ("creating", "evaluating")
EXPIRY = timedelta(minutes=12)


def missing() -> PublicError:
    return PublicError(404, "interview_missing", "Interview or source unavailable.")


def conflict() -> PublicError:
    return PublicError(
        409, "interview_changed", "This interview has changed. Reload to continue."
    )


def visible(owner: UUID) -> Select:
    matches = learning.sources(owner).with_only_columns(JobMatch.id).order_by(None)
    return select(Interview).where(
        Interview.user_id == owner,
        or_(Interview.match_id.is_(None), Interview.match_id.in_(matches)),
    )


async def get(
    db: AsyncSession,
    owner: UUID,
    sid: UUID,
    *,
    lock: bool = False,
    plan: bool = False,
    result: bool = False,
) -> Interview:
    stmt = visible(owner).where(Interview.id == sid)
    if lock:
        stmt = stmt.with_for_update(of=Interview)
    if plan:
        stmt = stmt.options(undefer(Interview.plan))
    if result:
        stmt = stmt.options(undefer(Interview.result))
    row = await db.scalar(stmt)
    if not row:
        raise missing()
    return row


async def expire(db: AsyncSession, owner: UUID) -> None:
    await db.execute(
        update(Interview)
        .where(
            Interview.user_id == owner,
            Interview.status.in_(ACTIVE),
            Interview.run_at < datetime.now(UTC) - EXPIRY,
        )
        .values(status="failed", stage="failed", error_code="interrupted")
    )
    await db.commit()


async def detail(db: AsyncSession, owner: UUID, sid: UUID) -> SessionView:
    row = await get(db, owner, sid, plan=True)
    if row.status in ACTIVE and row.run_at < datetime.now(UTC) - EXPIRY:
        await expire(db, owner)
        row = await get(db, owner, sid, plan=True)
    q = None
    if row.status == "in_progress" and row.plan:
        q = writer.public(Planned.model_validate(row.plan[row.current_index]))
    return SessionView(run=Run.model_validate(row), question=q)


async def profile_lock(db: AsyncSession, owner: UUID) -> StudentProfile:
    profile = await db.scalar(
        select(StudentProfile).where(StudentProfile.user_id == owner).with_for_update()
    )
    if not profile:
        raise missing()
    return profile


async def require_capacity(db: AsyncSession, owner: UUID) -> None:
    """Caller holds the owner's profile lock until the run is committed."""
    active = select(Interview.id).where(
        Interview.user_id == owner,
        Interview.status.in_(ACTIVE),
        Interview.run_at >= datetime.now(UTC) - EXPIRY,
    )
    if await db.scalar(active.limit(1)):
        raise PublicError(
            409,
            "interview_busy",
            "Wait for your other interview workflow to finish and try again.",
        )


def signature(cfg: Settings, rubric: str = grading.VERSION) -> str:
    data = cfg.model_dump(mode="json", include=set(Settings.model_fields))
    data["role"] = " ".join(cfg.role.casefold().split())
    data["focus"] = [t.casefold() for t in cfg.focus]
    return sha256(json.dumps([rubric, data], sort_keys=True).encode()).hexdigest()


async def start(db: AsyncSession, owner: UUID, body: Start) -> tuple[Run, bool]:
    await expire(db, owner)
    profile = await profile_lock(db, owner)
    if not all(writer.safe(v) for v in (body.role, *body.focus)):
        raise PublicError(
            422,
            "invalid_topic",
            "Use a role and topics without embedded instructions or links.",
        )
    old = await db.scalar(
        select(Interview).where(
            Interview.user_id == owner, Interview.request_id == body.request_id
        )
    )
    if old:
        if old.comparison != signature(body, old.rubric):
            raise conflict()
        return Run.model_validate(await get(db, owner, old.id)), False
    if body.match_id and not await db.scalar(
        learning.sources(owner).where(JobMatch.id == body.match_id)
    ):
        raise missing()
    if body.profile_at and profile.updated_at != body.profile_at:
        raise PublicError(
            409, "profile_changed", "Reload and confirm the current profile."
        )
    recent = await db.scalar(
        select(func.count())
        .select_from(Interview)
        .where(
            Interview.user_id == owner,
            Interview.created_at > datetime.now(UTC) - timedelta(minutes=5),
        )
    )
    if recent is not None and recent >= 10:
        raise PublicError(
            429,
            "interview_limit",
            "Wait a few minutes before starting more interviews.",
        )
    await require_capacity(db, owner)
    row = Interview(
        **body.model_dump(),
        user_id=owner,
        comparison=signature(body),
        rubric=grading.VERSION,
        status="creating",
        stage="queued",
    )
    db.add(row)
    await db.commit()
    return Run.model_validate(row), True


async def check_source(
    db: AsyncSession, owner: UUID, mid: UUID, indexed_at: datetime | None
) -> None:
    if not indexed_at:
        raise conflict()
    stmt = (
        tailor.indexed_match(owner, mid)
        .with_only_columns(JobMatch.id)
        .where(
            Document.indexed_at == indexed_at,
            ResumeVersion.status == "ready",
            ResumeVersion.confirmed_at
            == cast(JobMatch.facts["confirmed_at"].astext, DateTime(timezone=True)),
        )
        .with_for_update()
    )
    if not await db.scalar(stmt):
        raise conflict()


async def context(
    db: AsyncSession, engine: Indexer, owner: UUID, run: Run
) -> writer.Context:
    subjects: list[writer.Subject] = []
    projects: list[writer.Subject] = []
    weak: set[str] = set()
    indexed_at = None
    note = "Using your role and focus only. No confirmed experience assumed."
    if run.match_id:
        report, snapshot, data, _, _, indexed_at = await tailor.inputs(
            db, engine, owner, run.match_id
        )
        answers = await learning.answers(db, owner, run.match_id)
        weak = {terms(t.skill) for t in gaps.analyze(report, answers)}
        for finding in report.findings:
            req = finding.requirement
            if not writer.safe(req.text):
                raise conflict()
            parts = criteria(req)
            for part in parts or [req.text]:
                label = req.text if terms(req.text) == terms(part) else part
                subjects.append(
                    writer.Subject(label, f"JD {req.id} · {finding.classification}")
                )
        for project in data.projects:
            if project.title and writer.safe(project.title):
                projects.append(writer.Subject(project.title[:120], "reviewed project"))
        # Snapshot includes reviewed corrections and only explicitly opted-in profile facts.
        for fact in snapshot.entries:
            if (
                (
                    fact.key.endswith(".technologies")
                    or fact.section
                    in ("technical_skills", "programming_languages", "frameworks_tools")
                )
                and len(fact.text) <= 120
                and writer.safe(fact.text)
            ):
                subjects.append(
                    writer.Subject(fact.text, fact.origin + " · " + fact.key)
                )
        if data.experience:
            subjects.insert(
                1,
                writer.Subject(
                    "work or internship responsibilities",
                    "reviewed experience · choose your own example",
                ),
            )
        note = "Using the selected match and its reviewed source. Job criteria are practice topics, not assumed experience."
        if not any(f.evidence for f in report.findings):
            note += " No reviewed evidence matched the requirements."
    elif run.profile_at:
        profile = await db.scalar(
            select(StudentProfile).where(
                StudentProfile.user_id == owner,
                StudentProfile.updated_at == run.profile_at,
            )
        )
        if not profile:
            raise conflict()
        subjects.extend(
            writer.Subject(s, "Confirmed profile")
            for s in profile.technical_skills
            if writer.safe(s)
        )
        if subjects:
            note = "Using the skills you confirmed for this profile interview."
    if run.kind in ("project", "mixed") and not projects:
        note += " Project scenarios are hypothetical."
    return writer.Context(subjects, projects, weak, note, indexed_at)


def reset_run(row: Interview, status: str) -> None:
    row.run_id = uuid4()
    row.run_at = datetime.now(UTC)
    row.status = status
    row.stage = "queued"
    row.error_code = None
    row.evaluated = 0


async def answer(
    db: AsyncSession, owner: UUID, sid: UUID, body: Submit
) -> tuple[Run, bool]:
    # Keep the same lock order as retry and practice decisions.
    await profile_lock(db, owner)
    row = await get(db, owner, sid, lock=True, plan=True)
    old = await db.scalar(
        select(Answer).where(
            Answer.user_id == owner,
            Answer.session_id == sid,
            Answer.request_id == body.request_id,
        )
    )
    if old:
        if (old.question_id, old.body) != (body.question_id, body.body):
            raise conflict()
        return Run.model_validate(row), False
    if (
        row.status != "in_progress"
        or not row.plan
        or str(body.question_id) != row.plan[row.current_index]["id"]
    ):
        raise conflict()
    final = row.current_index + 1 == row.count
    if final:
        await require_capacity(db, owner)
    db.add(
        Answer(
            **body.model_dump(),
            user_id=owner,
            session_id=sid,
            position=row.current_index,
        )
    )
    row.current_index += 1
    if final:
        row.answered_at = datetime.now(UTC)
        reset_run(row, "evaluating")
    await db.commit()
    return Run.model_validate(row), final


async def transition(
    db: AsyncSession, owner: UUID, sid: UUID, body: Transition
) -> tuple[Run, bool]:
    if body.action == "retry":
        await profile_lock(db, owner)
    row = await get(db, owner, sid, lock=True)
    if row.run_id != body.run_id or row.status in ("completed", "abandoned"):
        raise conflict()
    if body.action == "retry":
        if row.status != "failed":
            raise conflict()
        if row.retries >= 3 and row.run_at > datetime.now(UTC) - timedelta(minutes=5):
            raise PublicError(429, "retry_limit", "Wait five minutes before retrying.")
        await require_capacity(db, owner)
        row.retries += 1
        reset_run(row, "evaluating" if row.current_index == row.count else "creating")
    else:
        row.stage = row.status = "abandoned"
    await db.commit()
    return Run.model_validate(row), body.action == "retry"


async def step(
    db: AsyncSession, owner: UUID, run: Run, stage: str, **values: object
) -> None:
    # Compare-and-set against this exact workflow attempt. A late task cannot overwrite a retry.
    stmt = update(Interview).where(
        Interview.user_id == owner,
        Interview.id == run.id,
        Interview.run_id == run.run_id,
        Interview.status == run.status,
    )
    if stage != "failed":
        stmt = stmt.where(
            Interview.id.in_(visible(owner).with_only_columns(Interview.id))
        )
    if not await db.scalar(stmt.values(stage=stage, **values).returning(Interview.id)):
        raise conflict()
    await db.commit()
    code = values.get("error_code")
    run_event("interview", run.run_id, stage, code if isinstance(code, str) else None)


async def answers(db: AsyncSession, owner: UUID, sid: UUID) -> list[Answer]:
    return list(
        await db.scalars(
            select(Answer)
            .where(Answer.user_id == owner, Answer.session_id == sid)
            .order_by(Answer.position)
        )
    )


async def transcript(
    db: AsyncSession, owner: UUID, row: Interview
) -> list[tuple[Planned, Answer]]:
    records = await answers(db, owner, row.id)
    plan = [Planned.model_validate(v) for v in row.plan or []]
    if len(records) != row.count or len(plan) != row.count:
        raise conflict()
    pairs = list(zip(plan, records, strict=True))
    if any(q.id != a.question_id or a.position != i for i, (q, a) in enumerate(pairs)):
        raise conflict()
    return pairs


async def stats(db: AsyncSession, owner: UUID) -> Stats:
    query = visible(owner).with_only_columns(
        func.count(Interview.id),
        func.count().filter(Interview.status == "completed"),
        func.count().filter(Interview.status == "in_progress"),
    )
    total, completed, active = (await db.execute(query)).one()
    return Stats(total=total, completed=completed, active=active)


def history(
    owner: UUID, role: str | None, kind: str | None, day: date | None
) -> Select:
    stmt = visible(owner)
    if role:
        stmt = stmt.where(
            func.lower(Interview.role).contains(role.lower(), autoescape=True)
        )
    if kind:
        stmt = stmt.where(Interview.kind == kind)
    if day:
        start = datetime.combine(day, datetime.min.time(), UTC)
        stmt = stmt.where(Interview.created_at >= start)
        if day != date.max:
            stmt = stmt.where(Interview.created_at < start + timedelta(days=1))
    return stmt.order_by(Interview.created_at.desc(), Interview.id)
