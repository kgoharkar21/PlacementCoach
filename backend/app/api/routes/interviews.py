from datetime import UTC, date, datetime
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request, Response

from app.api.routes.jobs import Page
from app.core.identity import Session, Student, check_origin
from app.repositories import interview_practice as practice
from app.repositories import interviews as repo
from app.schemas.interviews import (
    Decision,
    Feedback,
    Kind,
    Practice,
    Run,
    SessionView,
    Start,
    Stats,
    Submit,
    Suggestion,
    Transition,
)
from app.schemas.jobs import Listing

router = APIRouter(
    prefix="/interviews", tags=["Interviews"], dependencies=[Depends(check_origin)]
)
PATH = "/{sid}"


def schedule(
    result: tuple[Run, bool],
    owner: UUID,
    request: Request,
    response: Response,
    tasks: BackgroundTasks,
) -> Run:
    run, launch = result
    if launch:
        tasks.add_task(request.app.state.interviews.execute, owner, run)
    if run.status in repo.ACTIVE:
        response.status_code = 202
        response.headers["Location"] = f"/api/v1/interviews/{run.id}/status"
    return run


@router.post("")
async def create(
    body: Start,
    db: Session,
    student: Student,
    request: Request,
    response: Response,
    tasks: BackgroundTasks,
) -> Run:
    return schedule(
        await repo.start(db, student.id, body), student.id, request, response, tasks
    )


@router.get("")
async def history(
    db: Session,
    student: Student,
    page: Page = 1,
    role: str | None = Query(None, max_length=120, pattern=r"^[^\x00]*$"),
    kind: Kind | None = None,
    day: date | None = None,
) -> Listing[Run]:
    rows = (
        await db.scalars(
            repo.history(student.id, role, kind, day).offset((page - 1) * 10).limit(11)
        )
    ).all()
    return Listing[Run](
        items=[Run.model_validate(r) for r in rows[:10]], more=len(rows) > 10
    )


@router.get("/stats")
async def stats(db: Session, student: Student) -> Stats:
    return await repo.stats(db, student.id)


@router.get("/practice")
async def exercises(db: Session, student: Student, page: Page = 1) -> Listing[Practice]:
    rows = (
        await db.scalars(practice.library(student.id).offset((page - 1) * 10).limit(11))
    ).all()
    return Listing[Practice](
        items=[Practice.model_validate(r) for r in rows[:10]], more=len(rows) > 10
    )


@router.get(PATH)
async def detail(sid: UUID, db: Session, student: Student) -> SessionView:
    return await repo.detail(db, student.id, sid)


@router.get(PATH + "/status")
async def status(sid: UUID, db: Session, student: Student) -> Run:
    row = await repo.get(db, student.id, sid)
    if row.status in repo.ACTIVE and row.run_at < datetime.now(UTC) - repo.EXPIRY:
        await repo.expire(db, student.id)
        row = await repo.get(db, student.id, sid)
    return Run.model_validate(row)


@router.post(PATH + "/answers")
async def answer(
    sid: UUID,
    body: Submit,
    db: Session,
    student: Student,
    request: Request,
    response: Response,
    tasks: BackgroundTasks,
) -> Run:
    return schedule(
        await repo.answer(db, student.id, sid, body),
        student.id,
        request,
        response,
        tasks,
    )


@router.post(PATH + "/transition")
async def transition(
    sid: UUID,
    body: Transition,
    db: Session,
    student: Student,
    request: Request,
    response: Response,
    tasks: BackgroundTasks,
) -> Run:
    return schedule(
        await repo.transition(db, student.id, sid, body),
        student.id,
        request,
        response,
        tasks,
    )


@router.get(PATH + "/feedback")
async def feedback(
    sid: UUID, db: Session, student: Student, request: Request
) -> Feedback:
    return await practice.feedback(db, request.app.state.indexer, student.id, sid)


@router.post(PATH + "/practice/{aid}")
async def decide(
    sid: UUID, aid: UUID, body: Decision, db: Session, student: Student
) -> Suggestion:
    return await practice.decide(db, student.id, sid, aid, body)
