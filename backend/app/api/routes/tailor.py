from datetime import UTC, datetime, timedelta
from io import BytesIO
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool

from app.api.routes.jobs import Page
from app.core.errors import PublicError
from app.core.identity import Session, Student, check_origin
from app.repositories import tailor as repo
from app.schemas.jobs import Listing
from app.schemas.tailor import (
    Attempt,
    Entry,
    Format,
    Preview,
    Quiz,
    Result,
    Run,
    Source,
    Start,
    Submit,
)
from app.services.exports import MIME

router = APIRouter(
    prefix="/resume-tailors",
    tags=["Resume Tailor"],
    dependencies=[Depends(check_origin)],
)


@router.get("/sources/{rid}")
async def sources(
    rid: UUID, db: Session, student: Student, page: Page = 1, match: UUID | None = None
) -> Listing[Source]:
    rows = (
        (
            await db.execute(
                repo.sources(student.id, rid, match).limit(11).offset((page - 1) * 10)
            )
        )
        .mappings()
        .all()
    )
    return Listing[Source](
        items=[Source.model_validate(r) for r in rows[:10]], more=len(rows) > 10
    )


@router.post("", status_code=202)
async def start(
    body: Start,
    db: Session,
    student: Student,
    request: Request,
    response: Response,
    tasks: BackgroundTasks,
) -> Run:
    run, new = await repo.queue(db, student.id, body)
    if new:
        tasks.add_task(request.app.state.tailor.execute, student.id, run, body.edits)
    response.headers["Location"] = f"/api/v1/resume-tailors/{run.id}/status"
    return run


@router.get("")
async def history(db: Session, student: Student, page: Page = 1) -> Listing[Entry]:
    rows = await repo.history(db, student.id, page)
    return Listing[Entry](items=rows[:10], more=len(rows) > 10)


@router.get("/{vid}/status")
async def status(vid: UUID, db: Session, student: Student) -> Run:
    row = await repo.version(db, student.id, vid, ready=False)
    if not row.completed_at and row.created_at < datetime.now(UTC) - timedelta(
        minutes=4
    ):
        await repo.expire(db, student.id)
        row = await repo.version(db, student.id, vid, ready=False)
    return Run.model_validate(row)


@router.get("/{vid}/preview")
async def preview(vid: UUID, db: Session, student: Student) -> Preview:
    return await repo.preview(db, student.id, vid)


@router.get("/{vid}/quiz")
async def questions(vid: UUID, db: Session, student: Student) -> Quiz:
    await repo.version(db, student.id, vid)
    return Quiz.model_validate(await repo.questions(db, student.id, vid))


@router.post("/{vid}/attempts", status_code=201)
async def submit(vid: UUID, body: Submit, db: Session, student: Student) -> Result:
    return await repo.record(db, student.id, vid, body)


@router.get("/{vid}/attempts")
async def attempts(
    vid: UUID, db: Session, student: Student, page: Page = 1
) -> Listing[Attempt]:
    await repo.version(db, student.id, vid)
    rows = (
        await db.scalars(
            repo.attempts(student.id, vid).limit(11).offset((page - 1) * 10)
        )
    ).all()
    return Listing[Attempt](
        items=[Attempt.model_validate(r) for r in rows[:10]], more=len(rows) > 10
    )


@router.get("/{vid}/attempts/{aid}")
async def result(vid: UUID, aid: UUID, db: Session, student: Student) -> Result:
    return await repo.result(db, student.id, vid, aid)


@router.get("/{vid}/download/{fmt}", response_class=StreamingResponse)
async def download(
    vid: UUID, fmt: Format, db: Session, student: Student, request: Request
) -> StreamingResponse:
    row = await repo.version(db, student.id, vid, export=True)
    if not await repo.unlocked(db, student.id, vid):
        raise PublicError(403, "locked", "Pass this version’s quiz before downloading.")
    await db.commit()
    blob = await run_in_threadpool(
        request.app.state.tailor.store.read, row.exports, fmt
    )
    stream = BytesIO(blob)
    return StreamingResponse(
        iter(lambda: stream.read(65536), b""),
        media_type=MIME[fmt],
        headers={
            "Content-Disposition": f'attachment; filename="resume-v{row.number}.{fmt}"',
            "Content-Length": str(len(blob)),
            "X-Content-Type-Options": "nosniff",
            "Cross-Origin-Resource-Policy": "same-origin",
        },
    )
