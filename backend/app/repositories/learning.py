"""All read/write paths intersect with the student's still-visible completed matches."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.core.errors import PublicError
from app.models import JobMatch as Match
from app.models import LearningPlan as Plan
from app.models import LearningTask as TaskRow
from app.models import SkillGap, StudentProfile
from app.rag import study
from app.rag.ingest import Indexer
from app.repositories.jobs import runs, verify
from app.schemas.jobs import Report
from app.schemas.learning import (
    Action,
    Add,
    Approve,
    Clarify,
    Confirmation,
    Details,
    Edit,
    GapReport,
    Generate,
    PlanSummary,
    Preferences,
    Roadmap,
    Source,
    Task,
    Topic,
)
from app.services.gaps import analyze, check_budget, invalid, prioritize, today
from app.services.roadmap import apply, milestones, progress, validate
from sqlalchemy import Select, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import undefer


def missing() -> PublicError:
    return PublicError(404, "learning_missing", "Learning record unavailable.")


def stale() -> PublicError:
    return PublicError(
        409, "learning_conflict", "This record changed. Reload before continuing."
    )


def sources(owner: UUID) -> Select:
    return (
        runs(owner)
        .where(Match.status == "completed")
        .with_only_columns(
            Match.id,
            Match.job_id,
            Match.resume_version_id,
            Match.filename,
            Match.version_number,
            Match.result["overview"]["role"].astext.label("role"),
            Match.result["overview"]["company"].astext.label("company"),
            Match.created_at,
        )
    )


def library(owner: UUID) -> Select:
    return (
        select(Plan)
        .where(
            Plan.user_id == owner,
            Plan.job_match_id.in_(
                sources(owner).with_only_columns(Match.id).order_by(None)
            ),
        )
        .order_by(Plan.created_at.desc(), Plan.id)
    )


async def plan(db: AsyncSession, owner: UUID, pid: UUID, *, lock: bool = False) -> Plan:
    stmt = library(owner).where(Plan.id == pid)
    row = await db.scalar(stmt.with_for_update() if lock else stmt)
    if not row:
        raise missing()
    if row.stage not in ("ready", "failed") and row.created_at < datetime.now(
        UTC
    ) - timedelta(minutes=5):
        await db.execute(
            update(Plan)
            .where(Plan.user_id == owner, Plan.id == pid, Plan.stage == row.stage)
            .values(stage="failed", error_code="expired")
        )
        await db.commit()
        await db.refresh(row)
    return row


async def latest(db: AsyncSession, owner: UUID, mid: UUID) -> Plan | None:
    return await db.scalar(
        select(Plan)
        .where(Plan.user_id == owner, Plan.job_match_id == mid, Plan.stage != "failed")
        .order_by(Plan.created_at.desc())
        .limit(1)
    )


async def answers(db: AsyncSession, owner: UUID, mid: UUID) -> dict[str, Confirmation]:
    rows = await db.scalars(
        select(SkillGap)
        .where(SkillGap.user_id == owner, SkillGap.job_match_id == mid)
        .distinct(SkillGap.requirement_id)
        .order_by(SkillGap.requirement_id, SkillGap.id.desc())
    )
    return {r.requirement_id: Confirmation.model_validate(r) for r in rows}


def version(items: dict[str, Confirmation]) -> int:
    return max((v.id for v in items.values()), default=0)


async def snapshot(
    db: AsyncSession, engine: Indexer, owner: UUID, mid: UUID, *, lock: bool = False
) -> tuple[Match, Report, dict[str, Confirmation]]:
    stmt = (
        runs(owner)
        .where(Match.status == "completed", Match.id == mid)
        .options(undefer(Match.facts), undefer(Match.result))
    )
    row = await db.scalar(stmt.with_for_update(of=Match) if lock else stmt)
    if not row:
        raise missing()
    report = Report.model_validate(row.result)
    await verify(db, engine, owner, row, report, saving=False)
    return row, report, await answers(db, owner, mid)


async def gaps(
    db: AsyncSession,
    engine: Indexer,
    owner: UUID,
    mid: UUID,
    body: Clarify | None = None,
) -> GapReport:
    row, report, items = await snapshot(db, engine, owner, mid, lock=bool(body))
    if body:
        rid = body.requirement_id
        if not any(
            f.requirement.id == rid and f.classification == "unverified"
            for f in report.findings
        ):
            raise invalid("Only unverified requirements accept an answer.")
        if rid not in items or items[rid].answer != body.answer:
            answer = SkillGap(user_id=owner, job_match_id=mid, **body.model_dump())
            db.add(answer)
            await db.flush()
            items[rid] = Confirmation.model_validate(answer)
    roles = await db.scalar(
        select(StudentProfile.target_roles).where(StudentProfile.user_id == owner)
    )
    source = Source(
        id=row.id,
        job_id=row.job_id,
        resume_version_id=row.resume_version_id,
        filename=row.filename,
        version_number=row.version_number,
        role=report.overview.role,
        company=report.overview.company,
        created_at=row.created_at,
    )
    goal = source.role or (roles[0] if roles else "")
    prior = await latest(db, owner, mid)
    response = GapReport(
        source=source,
        goal=goal,
        findings=report.findings,
        answers=items,
        clarification_id=version(items),
        topics=prioritize(analyze(report, items), goal),
        latest_plan_id=prior.id if prior else None,
        today=today(),
        materials=await study.titles(db, engine, owner),
    )
    if body:
        await db.commit()
    return response


async def queue(
    db: AsyncSession, engine: Indexer, owner: UUID, body: Generate
) -> tuple[PlanSummary, list[Topic]]:
    await db.scalar(
        select(StudentProfile.user_id)
        .where(StudentProfile.user_id == owner)
        .with_for_update()
    )
    mid = body.job_match_id
    _, report, items = await snapshot(db, engine, owner, mid, lock=True)
    prefs = body.preferences.model_dump(mode="json")
    old = await db.scalar(
        select(Plan).where(Plan.user_id == owner, Plan.request_id == body.request_id)
    )
    if bool(body.parent_id) != body.confirm_regeneration:
        raise stale()
    if old:
        if (old.job_match_id, old.parent_id, old.preferences, old.clarification_id) != (
            mid,
            body.parent_id,
            prefs,
            body.clarification_id,
        ):
            raise stale()
        return PlanSummary.model_validate(old), []
    prior = await latest(db, owner, mid)
    if prior and prior.stage != "ready":
        prior = await plan(db, owner, prior.id)
        if prior.stage == "failed":
            raise stale()
    if body.parent_id:
        parent = await plan(db, owner, body.parent_id)
        if parent.job_match_id != mid:
            raise missing()
        if parent.stage != "ready" or not prior or parent.id != prior.id:
            raise stale()
    elif prior:
        raise stale()
    if body.clarification_id != version(items):
        raise stale()
    await db.execute(
        update(Plan)
        .where(
            Plan.user_id == owner,
            Plan.stage.not_in(("ready", "failed")),
            Plan.created_at < datetime.now(UTC) - timedelta(minutes=5),
        )
        .values(stage="failed", error_code="expired")
    )
    if await db.scalar(
        select(Plan.id)
        .where(Plan.user_id == owner, Plan.stage.not_in(("ready", "failed")))
        .limit(1)
    ):
        raise PublicError(
            409, "running", "Check your roadmaps before starting another plan."
        )
    topics = analyze(report, items)
    check_budget(body.preferences, len(topics))
    stmt = (
        insert(Plan)
        .values(
            user_id=owner,
            job_match_id=mid,
            parent_id=body.parent_id,
            preferences=prefs,
            request_id=body.request_id,
            clarification_id=body.clarification_id,
        )
        .on_conflict_do_nothing(constraint="uq_plan_request")
        .returning(Plan)
    )
    row = await db.scalar(stmt)
    if not row:
        raise stale()
    result = PlanSummary.model_validate(row)
    await db.commit()
    return result, topics


async def tasks(db: AsyncSession, owner: UUID, pid: UUID) -> list[TaskRow]:
    return list(
        await db.scalars(
            select(TaskRow)
            .where(TaskRow.user_id == owner, TaskRow.plan_id == pid)
            .order_by(TaskRow.position)
        )
    )


async def detail(
    db: AsyncSession,
    engine: Indexer,
    owner: UUID,
    row: Plan,
    rows: list[TaskRow] | None = None,
) -> Roadmap:
    summary = PlanSummary.model_validate(row)
    source = (
        (await db.execute(sources(owner).where(Match.id == row.job_match_id)))
        .mappings()
        .one_or_none()
    )
    if not source:
        raise missing()
    if rows is None:
        rows = await tasks(db, owner, row.id)
    saved = [Task.model_validate(t) for t in rows]
    refs = await study.citations(
        db,
        engine,
        owner,
        {t.details.resource_id for t in saved if t.details.resource_id},
    )
    for task in saved:
        d = task.details
        ref = refs.get(d.resource_id) if d.resource_id else None
        d.resource = ref if ref and study.relevant(ref, d.topic.skill) else None
    return Roadmap(
        plan=summary,
        title=summary.title,
        source=Source.model_validate(source),
        weeks=milestones(saved, summary.preferences.start),
        progress=progress(saved),
        dismissed=[t for t in saved if t.status == "dismissed"],
        today=today(),
    )


async def transition(
    db: AsyncSession, owner: UUID, pid: UUID, stage: str, code: str | None
) -> None:
    stmt = update(Plan).where(
        Plan.id == pid, Plan.user_id == owner, Plan.stage.not_in(("ready", "failed"))
    )
    if stage == "analyzing":
        stmt = stmt.where(
            Plan.stage == "queued",
            Plan.job_match_id.in_(
                sources(owner).with_only_columns(Match.id).order_by(None)
            ),
        )
    if not await db.scalar(
        stmt.values(stage=stage, error_code=code).returning(Plan.id)
    ):
        raise stale()
    await db.commit()


async def lock_match(db: AsyncSession, owner: UUID, mid: UUID) -> None:
    if not await db.scalar(
        sources(owner)
        .where(Match.id == mid)
        .with_only_columns(Match.id)
        .with_for_update(of=Match)
    ):
        raise missing()


async def publish(
    db: AsyncSession, owner: UUID, run: PlanSummary, draft: list[Details]
) -> None:
    await lock_match(db, owner, run.job_match_id)
    row = await plan(db, owner, run.id, lock=True)
    if (
        row.stage != "validating"
        or version(await answers(db, owner, row.job_match_id)) != row.clarification_id
    ):
        raise stale()
    db.add_all(
        [
            TaskRow(
                user_id=owner,
                plan_id=row.id,
                position=i,
                details=d.model_dump(mode="json"),
            )
            for i, d in enumerate(draft)
        ]
    )
    row.stage = "ready"
    await db.commit()


async def change_plan(
    db: AsyncSession,
    engine: Indexer,
    owner: UUID,
    pid: UUID,
    body: Approve | Add | Edit | Action,
    tid: UUID | None = None,
) -> Roadmap:
    if isinstance(body, Approve):
        mid = await db.scalar(
            select(Plan.job_match_id).where(Plan.id == pid, Plan.user_id == owner)
        )
        if not mid:
            raise missing()
        await lock_match(db, owner, mid)
    row = await plan(db, owner, pid, lock=True)
    if (
        row.revision != body.revision
        or row.stage != "ready"
        or row.status == "archived"
    ):
        raise stale()
    rows = await tasks(db, owner, pid)
    saved = [Task.model_validate(t) for t in rows]
    now = datetime.now(UTC)
    if isinstance(body, Approve):
        current = await latest(db, owner, row.job_match_id)
        if (
            row.status != "draft"
            or current != row
            or row.clarification_id
            != version(await answers(db, owner, row.job_match_id))
        ):
            raise stale()
        if not any(t.status != "dismissed" for t in saved):
            raise invalid("Add a task before approving this plan.")
        if row.parent_id:
            if not body.replace:
                raise invalid("Confirm replacement before approving a new version.")
            await db.execute(
                update(Plan)
                .where(
                    Plan.user_id == owner,
                    Plan.job_match_id == row.job_match_id,
                    Plan.id != pid,
                    Plan.stage == "ready",
                    Plan.status != "archived",
                )
                .values(status="archived", revision=Plan.revision + 1)
            )
        row.approved_at = now
        row.status = "active"
    else:
        saved = apply(saved, row.status, body, tid, now)
    validate(
        [t.details for t in saved if t.status != "dismissed"],
        Preferences.model_validate(row.preferences),
    )
    if row.status != "draft":
        stats = progress(saved)
        row.status = (
            "completed" if stats.total and stats.total == stats.completed else "active"
        )
    by_id = {r.id: r for r in rows}
    rows = []
    for i, t in enumerate(saved):
        record = by_id.get(t.id)
        if not record:
            record = TaskRow(id=t.id, user_id=owner, plan_id=pid)
            db.add(record)
        record.position = i
        record.status = t.status
        record.details = t.details.model_dump(mode="json")
        record.completed_at = t.completed_at
        if db.is_modified(record):
            record.updated_at = now
        rows.append(record)
    row.revision += 1
    await db.flush()
    result = await detail(db, engine, owner, row, rows)
    await db.commit()
    return result
