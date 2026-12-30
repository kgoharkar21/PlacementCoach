from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request, Response

from app.api.routes.jobs import Page
from app.core.identity import Session, Student, check_origin
from app.repositories import career as repo
from app.schemas.applications import RequestKey, Run
from app.schemas.career import Ask, History, Thread
from app.schemas.jobs import Listing

router = APIRouter(tags=["Career Assistant"], dependencies=[Depends(check_origin)])
ROOT = "/career-chat/conversations"
ITEM = ROOT + "/{cid}"


@router.post(ROOT, status_code=201)
async def create(body: RequestKey, db: Session, student: Student) -> Thread:
    return await repo.create(db, student.id, body.request_id)


@router.get(ROOT)
async def listing(db: Session, student: Student, page: Page = 1) -> Listing[Thread]:
    return await repo.listing(db, student.id, page)


@router.get(ITEM)
async def history(
    cid: UUID,
    db: Session,
    student: Student,
    request: Request,
    before: int | None = Query(None, gt=0, le=2147483647),
) -> History:
    return await repo.history(db, request.app.state.indexer, student.id, cid, before)


@router.delete(ITEM, status_code=204)
async def remove(cid: UUID, db: Session, student: Student) -> None:
    await db.delete(await repo.thread(db, student.id, cid, lock=True))
    await db.commit()


@router.post(ITEM + "/messages", status_code=202)
async def submit(
    cid: UUID,
    body: Ask,
    db: Session,
    student: Student,
    request: Request,
    response: Response,
    tasks: BackgroundTasks,
) -> Run:
    run, launch, previous = await repo.submit(db, student.id, cid, body)
    if launch:
        tasks.add_task(
            request.app.state.career.execute, student.id, run, body.question, previous
        )
    response.headers["Location"] = f"/api/v1/agent-runs/{run.id}"
    return run


@router.get("/agent-runs/{rid}")
async def status(rid: UUID, db: Session, student: Student) -> Run:
    return await repo.status(db, student.id, rid)
