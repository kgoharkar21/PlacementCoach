from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4

from app.core.errors import PublicError
from app.core.operations import run_event
from app.models import (
    AgentRun,
    JobMatch,
)
from app.models import Application as App
from app.models import ApplicationEvent as Activity
from app.models import JobDescription as Job
from app.models import TailoredResume as Version
from app.repositories import interviews, tailor
from app.schemas import applications as s
from app.schemas.jobs import Listing
from app.services.applications import CLOSED, STALE, WINDOW, changes, suggest
from app.services.gaps import today
from pydantic import ValidationError
from sqlalchemy import Select, case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import load_only


def missing() -> PublicError:
    return PublicError(404, "record_missing", "Record unavailable.")


def changed() -> PublicError:
    return PublicError(
        409, "record_changed", "This record has changed. Reload and review it."
    )


def priority() -> tuple:
    day = today()
    return (
        case(
            (App.status.in_(CLOSED), 5),
            (App.deadline <= day + WINDOW, 0),
            (App.next_date <= day, 1),
            (App.updated_at <= datetime.now(UTC) - STALE, 2),
            (App.status.in_(("Interview", "Online Assessment")), 3),
            else_=4,
        ),
        App.deadline.asc().nullslast(),
    )


async def totals(db: AsyncSession, owner: UUID) -> s.Totals:
    day = today()
    live = App.status.not_in(CLOSED)
    upcoming = live & App.deadline.between(day, day + WINDOW)
    row = (
        (
            await db.execute(
                select(
                    func.count().label("total"),
                    func.count().filter(live).label("active"),
                    func.count().filter(App.status == "Interview").label("interviews"),
                    func.count().filter(App.status == "Offer").label("offers"),
                    func.count().filter(App.status == "Rejected").label("rejected"),
                    func.count().filter(upcoming).label("upcoming"),
                    func.count().filter(live, App.deadline < day).label("overdue"),
                    func.min(App.deadline).filter(upcoming).label("nearest"),
                ).where(App.user_id == owner)
            )
        )
        .mappings()
        .one()
    )
    return s.Totals(**row, today=day)


async def overview(db: AsyncSession, owner: UUID, f: s.Filters) -> s.Overview:
    stmt = (
        select(App)
        .where(App.user_id == owner)
        .options(load_only(*(getattr(App, k) for k in s.Item.model_fields)))
    )
    if f.q:
        stmt = stmt.where(
            or_(
                App.company.icontains(f.q, autoescape=True),
                App.role.icontains(f.q, autoescape=True),
                App.notes.icontains(f.q, autoescape=True),
            )
        )
    if f.company:
        stmt = stmt.where(App.company.icontains(f.company, autoescape=True))
    if f.role:
        stmt = stmt.where(App.role.icontains(f.role, autoescape=True))
    if f.status:
        stmt = stmt.where(App.status == f.status)
    if f.applied_at:
        stmt = stmt.where(App.applied_at == f.applied_at)
    if f.deadline:
        stmt = stmt.where(
            App.status.not_in(CLOSED),
            App.deadline < today()
            if f.deadline == "overdue"
            else App.deadline.between(today(), today() + WINDOW),
        )
    order = {
        "priority": priority(),
        "recent": (),
        "deadline": (App.deadline.asc().nullslast(),),
        "company": (func.lower(App.company),),
        "applied": (App.applied_at.desc().nullslast(),),
    }
    rows = (
        await db.scalars(
            stmt.order_by(*order[f.sort], App.updated_at.desc(), App.id)
            .offset((f.page - 1) * 10)
            .limit(11)
        )
    ).all()
    return s.Overview(
        items=[s.Item.model_validate(r) for r in rows[:10]],
        more=len(rows) > 10,
        summary=await totals(db, owner),
    )


def jobs(owner: UUID) -> Select:
    return select(Job).where(Job.user_id == owner, Job.deleted_at.is_(None))


def versions(owner: UUID) -> Select:
    return (
        tailor.versions(owner)
        .where(Version.stage == "ready")
        .with_only_columns(
            Version.id,
            JobMatch.job_id,
            Version.number,
            JobMatch.result["overview"]["role"].astext,
            JobMatch.filename,
            Version.created_at,
        )
    )


async def choices(
    db: AsyncSession, owner: UUID, kind: Literal["jobs", "versions"], page: int
) -> Listing[s.Choice]:
    items = []
    if kind == "jobs":
        stmt = (
            jobs(owner)
            .with_only_columns(Job.id, Job.company, Job.role, Job.created_at)
            .order_by(Job.created_at.desc(), Job.id)
        )
        for jid, company, role, created in await db.execute(
            stmt.offset((page - 1) * 20).limit(21)
        ):
            items.append(
                s.Choice(
                    id=jid,
                    label=f"{company or 'Job'} · {role or 'Untitled'} · {created.date()} · {str(jid)[:6]}",
                )
            )
    else:
        for vid, jid, number, role, filename, created in await db.execute(
            versions(owner).offset((page - 1) * 20).limit(21)
        ):
            items.append(
                s.Choice(
                    id=vid,
                    job_id=jid,
                    label=f"{role or 'Resume'} · {filename} · v{number} · {created.date()} · {str(vid)[:6]}",
                )
            )
    return Listing(items=items[:20], more=len(items) > 20)


async def links(db: AsyncSession, owner: UUID, data: s.Fields, *, strict: bool) -> None:
    if data.job_id and not await db.scalar(
        jobs(owner).with_only_columns(Job.id).where(Job.id == data.job_id)
    ):
        if strict:
            raise missing()
        data.job_id = None
    if data.version_id:
        stmt = versions(owner).where(Version.id == data.version_id)
        if data.job_id:
            stmt = stmt.where(JobMatch.job_id == data.job_id)
        if not await db.scalar(stmt):
            if strict:
                raise missing()
            data.version_id = None


async def get(db: AsyncSession, owner: UUID, aid: UUID, *, lock: bool = False) -> App:
    stmt = select(App).where(App.id == aid, App.user_id == owner)
    row = await db.scalar(stmt.with_for_update() if lock else stmt)
    if not row:
        raise missing()
    return row


async def view(db: AsyncSession, row: App) -> s.Record:
    data = s.Record.model_validate(row)
    await links(db, row.user_id, data, strict=False)
    return data


def event(row: App, key: UUID, kind: str, details: list[str]) -> Activity:
    return Activity(
        user_id=row.user_id,
        application_id=row.id,
        request_id=key,
        revision=row.revision,
        event_type=kind,
        details=details,
    )


async def create(db: AsyncSession, owner: UUID, body: s.Create) -> s.Record:
    await interviews.profile_lock(db, owner)
    row = await db.scalar(
        select(App).where(App.user_id == owner, App.request_id == body.request_id)
    )
    if not row:
        await links(db, owner, body, strict=True)
        row = App(
            user_id=owner,
            **body.model_dump(exclude={"rounds"}),
            rounds=body.model_dump(mode="json")["rounds"],
        )
        db.add(row)
        await db.flush()
        details = [row.status]
        if row.deadline:
            details.append(f"Deadline · {row.deadline}")
        if row.applied_at:
            details.append(f"Application date · {row.applied_at}")
        db.add(event(row, body.request_id, "Application created", details))
        await db.commit()
    return await view(db, row)


def history(owner: UUID, aid: UUID) -> Select:
    return select(Activity).where(
        Activity.user_id == owner, Activity.application_id == aid
    )


async def events(
    db: AsyncSession, owner: UUID, aid: UUID, page: int
) -> Listing[s.Event]:
    await get(db, owner, aid)
    rows = (
        await db.scalars(
            history(owner, aid)
            .order_by(Activity.revision)
            .limit(21)
            .offset((page - 1) * 20)
        )
    ).all()
    return Listing(
        items=[s.Event.model_validate(r) for r in rows[:20]], more=len(rows) > 20
    )


async def change(
    db: AsyncSession, owner: UUID, aid: UUID, body: s.Update | s.Milestone | s.Approval
) -> s.Record:
    row = await get(db, owner, aid, lock=True)
    if await db.scalar(
        history(owner, aid).where(Activity.request_id == body.request_id)
    ):
        return await view(db, row)
    if isinstance(body, s.Milestone):
        kind, details = "Milestone", [body.note]
    else:
        old = s.Fields.model_validate(row)
        if isinstance(body, s.Approval):
            run = await db.scalar(
                select(AgentRun).where(
                    AgentRun.user_id == owner,
                    AgentRun.application_id == aid,
                    AgentRun.id == body.run_id,
                    AgentRun.status == "completed",
                )
            )
            if not run:
                raise missing()
            advice = suggest(await view(db, row), today())
            if (
                not advice
                or run.revision != row.revision
                or run.started_at.date() != today()
                or advice.action != body.action
            ):
                raise changed()
            patch = {"next_action": advice.action, "next_date": None}
            kind = "Suggestion accepted"
        else:
            if body.revision != row.revision:
                raise changed()
            patch = body.model_dump(
                exclude_unset=True, exclude={"request_id", "revision"}
            )
            kind = (
                "Status changed"
                if patch.get("status", row.status) != row.status
                else "Application updated"
            )
        try:
            new = s.Fields.model_validate({**old.model_dump(), **patch})
        except ValidationError:
            raise PublicError(
                422, "invalid_update", "Check required fields and next action."
            ) from None
        if {"version_id", "job_id"} & patch.keys():
            await links(db, owner, new, strict=True)
        details = changes(old, new)
        if not details:
            return await view(db, row)
        for key in patch:
            setattr(
                row,
                key,
                new.model_dump(mode="json")["rounds"]
                if key == "rounds"
                else getattr(new, key),
            )
    row.revision += 1
    row.updated_at = datetime.now(UTC)
    db.add(event(row, body.request_id, kind, details))
    await db.commit()
    return await view(db, row)


async def review(db: AsyncSession, owner: UUID, aid: UUID, key: UUID) -> s.Review:
    started = datetime.now(UTC)
    await interviews.profile_lock(db, owner)
    row = await get(db, owner, aid, lock=True)
    run = await db.scalar(
        select(AgentRun).where(AgentRun.user_id == owner, AgentRun.request_id == key)
    )
    advice = suggest(await view(db, row), today())
    if run:
        if (
            run.application_id != aid
            or run.revision != row.revision
            or run.started_at.date() != today()
        ):
            raise changed()
    else:
        now = datetime.now(UTC)
        run = AgentRun(
            id=uuid4(),
            user_id=owner,
            workflow="application_review",
            request_id=key,
            application_id=aid,
            revision=row.revision,
            status="completed",
            started_at=started,
            completed_at=now,
        )
        db.add(run)
        await db.commit()
        run_event("application_review", run.id, "completed")
    return s.Review(run=s.Run.model_validate(run), suggestion=advice)
