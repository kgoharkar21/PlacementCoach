from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request, Response
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from starlette.concurrency import run_in_threadpool

from app.api.routes.resumes import UPLOAD
from app.core.errors import PublicError
from app.core.identity import Session, Student, check_origin
from app.models import JobDescription as JD
from app.repositories import jobs
from app.schemas.jobs import (
    Analysis,
    CreateJob,
    Detail,
    EditJob,
    Gap,
    Job,
    Listing,
    Report,
    Run,
    Snapshot,
    Summary,
)
from app.services.jd import review_fields
from app.services.resumes import receive_pdf

router = APIRouter(prefix="/jobs", tags=["Jobs"], dependencies=[Depends(check_origin)])
Page = Annotated[int, Query(ge=1, le=1000000)]
MATCH = "/{jid}/matches/{mid}"


@router.post("/pdf", openapi_extra=UPLOAD)
async def import_pdf(request: Request, db: Session, student: Student) -> dict[str, str]:
    await db.commit()
    key = uuid4()
    async with request.app.state.pdf_slots:
        _, _, pages = await receive_pdf(request, key)
        try:
            text = "\n".join(p.normalized for p in pages).strip()
            if not text or len(text) > 12000:
                raise PublicError(
                    422,
                    "review_text",
                    "Paste up to 12,000 characters of readable job text instead.",
                )
            return {"description_text": text}
        finally:
            await run_in_threadpool(request.app.state.files.discard_incomplete, key)


@router.post("", status_code=201)
async def create(body: CreateJob, db: Session, student: Student) -> Job:
    stmt = (
        insert(JD)
        .values(user_id=student.id, **body.model_dump())
        .on_conflict_do_nothing(constraint="uq_job_request")
    )
    row = await db.scalar(stmt.returning(JD))
    if not row:
        row = await db.scalar(
            select(JD).where(
                JD.user_id == student.id,
                JD.request_id == body.request_id,
                JD.deleted_at.is_(None),
            )
        )
        if not row or any(getattr(row, k) != v for k, v in body.model_dump().items()):
            raise jobs.stale()
    await db.commit()
    return Job.model_validate(row)


@router.get("")
async def library(
    db: Session, student: Student, page: Page = 1, trash: bool = False
) -> Listing[Summary]:
    return await jobs.listing(db, student.id, page, trash)


@router.get("/{jid}")
async def get(jid: UUID, db: Session, student: Student) -> Job:
    return Job.model_validate(await jobs.job(db, student.id, jid))


@router.put("/{jid}")
async def edit(jid: UUID, body: EditJob, db: Session, student: Student) -> Job:
    row = await jobs.job(db, student.id, jid, lock=True)
    if row.revision != body.revision:
        raise jobs.stale()
    for key, value in body.model_dump(exclude={"revision"}).items():
        setattr(row, key, value)
    row.revision += 1
    row.updated_at = datetime.now(UTC)
    await db.commit()
    return Job.model_validate(row)


@router.delete("/{jid}", status_code=204)
async def delete(jid: UUID, db: Session, student: Student) -> None:
    row = await jobs.job(db, student.id, jid, lock=True)
    row.deleted_at = datetime.now(UTC)
    await db.commit()


@router.post("/{jid}/restore", status_code=204)
async def restore(jid: UUID, db: Session, student: Student) -> None:
    row = await jobs.job(db, student.id, jid, lock=True, trash=True)
    row.deleted_at = None
    await db.commit()


@router.post("/{jid}/analyze", status_code=202)
async def analyze(
    jid: UUID,
    body: Analysis,
    db: Session,
    student: Student,
    request: Request,
    response: Response,
    tasks: BackgroundTasks,
) -> Run:
    row, new = await jobs.queue(db, request.app.state.indexer, student.id, jid, body)
    if new:
        tasks.add_task(request.app.state.jobs.execute, student.id, row)
    response.headers["Location"] = f"/api/v1/jobs/{jid}/matches/{row.id}/status"
    return row


@router.get("/{jid}/matches")
async def history(
    jid: UUID, db: Session, student: Student, page: Page = 1
) -> Listing[Run]:
    return await jobs.history(db, student.id, jid, page)


@router.get(MATCH + "/status")
async def status(jid: UUID, mid: UUID, db: Session, student: Student) -> Run:
    row = await jobs.run(db, student.id, jid, mid)
    if not row.completed_at and row.created_at < datetime.now(UTC) - timedelta(
        seconds=180
    ):
        await jobs.expire(db, student.id)
        row = await jobs.run(db, student.id, jid, mid)
    return Run.model_validate(row)


@router.get(MATCH)
async def detail(
    jid: UUID, mid: UUID, db: Session, student: Student, request: Request
) -> Detail:
    row = await jobs.run(db, student.id, jid, mid, full=True)
    facts = Snapshot.model_validate(row.facts)
    result = Report.model_validate(row.result) if row.result else None
    if result:
        await jobs.verify(
            db, request.app.state.indexer, student.id, row, result, saving=False
        )
    return Detail(
        **Run.model_validate(row).model_dump(),
        jd_snapshot=row.jd_snapshot,
        review_fields=review_fields(row.jd_snapshot["description_text"])
        if row.status == "needs_review"
        else {},
        result=result,
        profile_updated_at=facts.profile_updated_at,
        confirmed_at=facts.confirmed_at,
    )


@router.post(MATCH + "/confirm-missing", status_code=201)
async def confirm(
    jid: UUID, mid: UUID, body: Gap, db: Session, student: Student, request: Request
) -> Run:
    return await jobs.clarify(db, request.app.state.indexer, student.id, jid, mid, body)
