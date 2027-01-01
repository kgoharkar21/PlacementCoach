"""Durable per-student chat admission, history and guarded publication."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.core.errors import PublicError
from app.core.operations import run_event
from app.models import AgentRun, Conversation, Message
from app.rag.ingest import Indexer
from app.repositories import career_sources as sources
from app.repositories.applications import changed, missing
from app.repositories.interviews import profile_lock
from app.schemas import career as s
from app.schemas.applications import Run
from app.schemas.jobs import Listing
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

ACTIVE = ("queued", "retrieving", "generating")


async def thread(
    db: AsyncSession, owner: UUID, cid: UUID, lock: bool = False
) -> Conversation:
    stmt = select(Conversation).where(
        Conversation.id == cid, Conversation.user_id == owner
    )
    row = await db.scalar(stmt.with_for_update() if lock else stmt)
    if not row:
        raise missing()
    return row


async def create(db: AsyncSession, owner: UUID, key: UUID) -> s.Thread:
    await profile_lock(db, owner)
    row = await db.scalar(
        select(Conversation).where(
            Conversation.user_id == owner, Conversation.request_id == key
        )
    )
    if not row:
        row = Conversation(user_id=owner, request_id=key, title="New conversation")
        db.add(row)
        await db.commit()
    return s.Thread.model_validate(row)


async def listing(db: AsyncSession, owner: UUID, page: int) -> Listing[s.Thread]:
    rows = (
        await db.scalars(
            select(Conversation)
            .where(Conversation.user_id == owner)
            .order_by(Conversation.updated_at.desc(), Conversation.id)
            .offset((page - 1) * 15)
            .limit(16)
        )
    ).all()
    return Listing(
        items=[s.Thread.model_validate(r) for r in rows[:15]], more=len(rows) > 15
    )


async def expire(db: AsyncSession, owner: UUID) -> None:
    now = datetime.now(UTC)
    await db.execute(
        update(AgentRun)
        .where(
            AgentRun.user_id == owner,
            AgentRun.status.in_(ACTIVE),
            AgentRun.started_at < now - timedelta(minutes=4),
        )
        .values(status="failed", error_code="interrupted", completed_at=now)
    )


async def status(db: AsyncSession, owner: UUID, rid: UUID) -> Run:
    row = await db.scalar(
        select(AgentRun).where(AgentRun.user_id == owner, AgentRun.id == rid)
    )
    if not row:
        raise missing()
    return await project_run(db, owner, row)


async def project_run(db: AsyncSession, owner: UUID, row: AgentRun) -> Run:
    if row.status in ACTIVE and row.started_at < datetime.now(UTC) - timedelta(
        minutes=4
    ):
        await expire(db, owner)
        await db.commit()
        await db.refresh(row)
    return Run.model_validate(row)


async def latest(db: AsyncSession, owner: UUID, cid: UUID) -> AgentRun | None:
    return await db.scalar(
        select(AgentRun)
        .where(AgentRun.user_id == owner, AgentRun.conversation_id == cid)
        .order_by(AgentRun.started_at.desc(), AgentRun.id)
        .limit(1)
    )


async def history(
    db: AsyncSession, engine: Indexer, owner: UUID, cid: UUID, before: int | None
) -> s.History:
    row = await thread(db, owner, cid)
    current = await latest(db, owner, cid)
    run = await project_run(db, owner, current) if current else None
    stmt = select(Message).where(
        Message.user_id == owner, Message.conversation_id == cid
    )
    if before:
        stmt = stmt.where(Message.id < before)
    rows = (await db.scalars(stmt.order_by(Message.id.desc()).limit(21))).all()
    turns = [s.Turn.model_validate(m) for m in reversed(rows[:20])]
    valid = await sources.authorized(
        db, engine, owner, [ref for t in turns for ref in t.citations]
    )
    for t in turns:
        if any(not sources.allowed(ref, valid) for ref in t.citations):
            t.scope = "unavailable"
            t.content = (
                "A source is no longer available. Ask again using your current records."
            )
            t.citations = []
    return s.History(
        conversation=s.Thread.model_validate(row),
        items=turns,
        more=len(rows) > 20,
        latest=run,
    )


async def submit(
    db: AsyncSession, owner: UUID, cid: UUID, body: s.Ask
) -> tuple[Run, bool, str]:
    await profile_lock(db, owner)
    row = await thread(db, owner, cid, lock=True)
    await expire(db, owner)
    existing = await db.scalar(
        select(AgentRun).where(
            AgentRun.user_id == owner, AgentRun.request_id == body.request_id
        )
    )
    if existing:
        if existing.conversation_id != cid:
            raise changed()
        await db.commit()
        return Run.model_validate(existing), False, ""
    last = await latest(db, owner, cid)
    recent = select(AgentRun).where(
        AgentRun.user_id == owner, AgentRun.workflow == "career_chat"
    )
    if await db.scalar(recent.where(AgentRun.status.in_(ACTIVE)).limit(1)):
        raise PublicError(409, "busy", "Wait for your current reply to finish.")
    if await db.scalar(
        recent.where(AgentRun.started_at >= datetime.now(UTC) - timedelta(minutes=5))
        .offset(19)
        .limit(1)
    ):
        raise PublicError(429, "chat_limit", "Try again in a few minutes.")
    previous = await db.scalar(
        select(Message.content)
        .where(
            Message.user_id == owner,
            Message.conversation_id == cid,
            Message.role == "user",
        )
        .order_by(Message.id.desc())
        .limit(1)
    )
    if body.retry_of and (
        not last
        or body.retry_of != last.id
        or last.status != "failed"
        or previous != body.question
    ):
        raise changed()
    run = AgentRun(
        user_id=owner,
        conversation_id=cid,
        workflow="career_chat",
        request_id=body.request_id,
        status="queued",
    )
    db.add(run)
    if not last:
        row.title = " ".join(body.question.split())[:80]
    row.updated_at = datetime.now(UTC)
    await db.flush()
    if not body.retry_of:
        db.add(
            Message(
                user_id=owner,
                conversation_id=cid,
                run_id=run.id,
                role="user",
                scope="question",
                content=body.question,
                citations=[],
            )
        )
    await db.commit()
    return Run.model_validate(run), True, previous or ""


async def step(
    db: AsyncSession,
    owner: UUID,
    run: Run,
    stage: str,
    *,
    error: str | None = None,
    answer: s.Answer | None = None,
) -> bool:
    previous = {
        "retrieving": "queued",
        "generating": "retrieving",
        "completed": "generating",
    }
    guard = AgentRun.status.in_(ACTIVE) if error else AgentRun.status == previous[stage]
    done = datetime.now(UTC) if error or answer else None
    result = await db.scalar(
        update(AgentRun)
        .where(
            AgentRun.user_id == owner,
            AgentRun.id == run.id,
            AgentRun.conversation_id == run.conversation_id,
            guard,
        )
        .values(status=stage, error_code=error, completed_at=done)
        .returning(AgentRun.id)
    )
    if result is None:
        return False
    if answer:
        db.add(
            Message(
                user_id=owner,
                conversation_id=run.conversation_id,
                run_id=run.id,
                role="assistant",
                **answer.model_dump(mode="json"),
            )
        )
    await db.commit()
    run_event("career", run.id, stage, error)
    return True
