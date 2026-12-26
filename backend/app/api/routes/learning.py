from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response

from app.api.routes.jobs import Page
from app.core.identity import Session, Student, check_origin
from app.rag import study
from app.repositories import learning as repo
from app.schemas.jobs import Listing
from app.schemas.learning import (
    Action,
    Add,
    Approve,
    Clarify,
    Edit,
    GapReport,
    Generate,
    Material,
    PlanSummary,
    Preferences,
    Roadmap,
    Source,
    Topic,
)
from app.services.gaps import analyze, check_budget, prioritize

router = APIRouter(
    prefix="/learning", tags=["Learning"], dependencies=[Depends(check_origin)]
)
PLAN = "/plans/{pid}"


@router.get("/reports")
async def reports(db: Session, student: Student, page: Page = 1) -> Listing[Source]:
    rows = (
        (await db.execute(repo.sources(student.id).limit(11).offset((page - 1) * 10)))
        .mappings()
        .all()
    )
    return Listing[Source](
        items=[Source.model_validate(r) for r in rows[:10]], more=len(rows) > 10
    )


@router.get("/reports/{mid}")
async def gaps(mid: UUID, db: Session, student: Student, request: Request) -> GapReport:
    return await repo.gaps(db, request.app.state.indexer, student.id, mid)


@router.post("/reports/{mid}/confirm")
async def clarify(
    mid: UUID, body: Clarify, db: Session, student: Student, request: Request
) -> GapReport:
    return await repo.gaps(db, request.app.state.indexer, student.id, mid, body)


@router.post("/reports/{mid}/priorities")
async def priorities(
    mid: UUID, body: Preferences, db: Session, student: Student, request: Request
) -> list[Topic]:
    _, report, answers = await repo.snapshot(
        db, request.app.state.indexer, student.id, mid
    )
    topics = analyze(report, answers)
    check_budget(body, len(topics))
    return prioritize(topics, body.goal, body)


@router.post("/materials")
async def material(
    body: Material, db: Session, student: Student, request: Request
) -> list[str]:
    engine = request.app.state.indexer
    await study.index(db, engine, student.id, body)
    return await study.titles(db, engine, student.id)


@router.post("/plans", status_code=202)
async def generate(
    body: Generate,
    db: Session,
    student: Student,
    request: Request,
    response: Response,
    tasks: BackgroundTasks,
) -> PlanSummary:
    run, topics = await repo.queue(db, request.app.state.indexer, student.id, body)
    if topics:
        tasks.add_task(request.app.state.learning.execute, student.id, run, topics)
    response.headers["Location"] = f"/api/v1/learning/plans/{run.id}/status"
    return run


@router.get("/plans")
async def plans(db: Session, student: Student, page: Page = 1) -> Listing[PlanSummary]:
    rows = (
        await db.scalars(repo.library(student.id).limit(11).offset((page - 1) * 10))
    ).all()
    return Listing[PlanSummary](
        items=[PlanSummary.model_validate(r) for r in rows[:10]], more=len(rows) > 10
    )


@router.get(PLAN + "/status")
async def status(pid: UUID, db: Session, student: Student) -> PlanSummary:
    return PlanSummary.model_validate(await repo.plan(db, student.id, pid))


@router.get(PLAN)
async def detail(pid: UUID, db: Session, student: Student, request: Request) -> Roadmap:
    return await repo.detail(
        db, request.app.state.indexer, student.id, await repo.plan(db, student.id, pid)
    )


@router.post(PLAN + "/approve")
async def approve(
    pid: UUID, body: Approve, db: Session, student: Student, request: Request
) -> Roadmap:
    return await repo.change_plan(db, request.app.state.indexer, student.id, pid, body)


@router.post(PLAN + "/tasks", status_code=201)
async def add(
    pid: UUID, body: Add, db: Session, student: Student, request: Request
) -> Roadmap:
    return await repo.change_plan(db, request.app.state.indexer, student.id, pid, body)


@router.put(PLAN + "/tasks/{tid}")
async def update(
    pid: UUID,
    tid: UUID,
    body: Edit | Action,
    db: Session,
    student: Student,
    request: Request,
) -> Roadmap:
    return await repo.change_plan(
        db, request.app.state.indexer, student.id, pid, body, tid
    )
