from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from starlette.background import BackgroundTask
from starlette.concurrency import run_in_threadpool

from app.core.identity import Session, Student, check_origin
from app.models import ResumeVersion
from app.rag.sources import source_pages
from app.schemas.resume import (
    Detail,
    Library,
    ResumeSummary,
    Review,
    UploadLimits,
    Version,
)
from app.services import resumes as service

router = APIRouter(
    prefix="/resumes", tags=["Resumes"], dependencies=[Depends(check_origin)]
)
UPLOAD = {
    "requestBody": {
        "required": True,
        "content": {
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "required": ["file"],
                    "properties": {"file": {"type": "string", "format": "binary"}},
                }
            }
        },
    }
}
VERSIONS = "/{rid}/versions"
ITEM = VERSIONS + "/{vid}"


@router.get("")
async def library(
    db: Session,
    student: Student,
    page: Annotated[int, Query(ge=1, le=1000000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 10,
    trash: bool = False,
) -> Library:
    return await service.library(db, student.id, page, page_size, trash)


@router.get("/limits")
async def limits(
    request: Request, db: Session, student: Student, rid: UUID | None = None
) -> UploadLimits:
    if rid:
        await service.parent(db, student.id, rid)
    config = request.app.state.settings
    return UploadLimits(
        max_bytes=config.resume_max_bytes, max_pages=config.resume_max_pages
    )


@router.post("", status_code=201, openapi_extra=UPLOAD)
async def upload(request: Request, db: Session, student: Student) -> Version:
    return await service.create_version(request, db, student.id, None)


@router.get("/{rid}")
async def summary(rid: UUID, db: Session, student: Student) -> ResumeSummary:
    resume = await service.parent(db, student.id, rid)

    result = (
        await db.execute(
            select(ResumeVersion, func.count().over())
            .where(
                ResumeVersion.user_id == student.id,
                ResumeVersion.resume_id == rid,
                ResumeVersion.deleted_at.is_(None),
            )
            .order_by(ResumeVersion.number.desc())
            .limit(1)
        )
    ).first()
    if not result:
        raise service.missing()
    latest, total = result
    return ResumeSummary(
        id=rid,
        created_at=resume.created_at,
        deleted_at=None,
        version_count=total,
        latest=Version.model_validate(latest),
    )


@router.get(VERSIONS)
async def history(rid: UUID, db: Session, student: Student) -> list[Version]:
    await service.parent(db, student.id, rid)
    rows = await db.scalars(
        select(ResumeVersion)
        .where(ResumeVersion.user_id == student.id, ResumeVersion.resume_id == rid)
        .order_by(ResumeVersion.number.desc())
    )
    return [Version.model_validate(row) for row in rows]


@router.post(VERSIONS, status_code=201, openapi_extra=UPLOAD)
async def replace(
    rid: UUID, request: Request, db: Session, student: Student
) -> Version:
    return await service.create_version(request, db, student.id, rid)


@router.get(ITEM)
async def detail(rid: UUID, vid: UUID, db: Session, student: Student) -> Detail:
    return Detail.model_validate(
        await service.version(db, student.id, rid, vid, full=True)
    )


@router.get(ITEM + "/preview", response_class=StreamingResponse)
async def preview(
    rid: UUID, vid: UUID, request: Request, db: Session, student: Student
) -> StreamingResponse:
    row = await service.version(db, student.id, rid, vid)
    await db.commit()
    source = await run_in_threadpool(request.app.state.files.open, row.storage_id)
    return StreamingResponse(
        iter(lambda: source.read(65536), b""),
        background=BackgroundTask(source.close),
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'inline; filename="resume.pdf"',
            "X-Content-Type-Options": "nosniff",
            "Cross-Origin-Resource-Policy": "same-origin",
            "X-Frame-Options": "SAMEORIGIN",
        },
    )


@router.put(ITEM + "/extracted-data")
async def review(
    rid: UUID,
    vid: UUID,
    review: Review,
    db: Session,
    student: Student,
    request: Request,
    tasks: BackgroundTasks,
) -> Detail:
    detail = await service.review_version(db, student.id, rid, vid, review)
    if detail.status == "ready":
        engine = request.app.state.indexer
        _, fingerprint = source_pages([p.model_dump() for p in detail.pages])
        row = await engine.register(db, student.id, vid, fingerprint)
        if engine.needs_work(row):
            tasks.add_task(engine.run, student.id, row.id)
    await db.commit()
    return detail


@router.post(ITEM + "/retry")
async def retry(rid: UUID, vid: UUID, db: Session, student: Student) -> Detail:
    detail = await service.review_version(db, student.id, rid, vid, None)
    await db.commit()
    return detail


@router.delete("/{rid}", status_code=204)
async def trash(rid: UUID, db: Session, student: Student) -> None:
    await service.change_trash(db, student.id, rid, None, False)


@router.post("/{rid}/restore", status_code=204)
async def restore(rid: UUID, db: Session, student: Student) -> None:
    await service.change_trash(db, student.id, rid, None, True)


@router.delete(ITEM, status_code=204)
async def trash_version(rid: UUID, vid: UUID, db: Session, student: Student) -> None:
    await service.change_trash(db, student.id, rid, vid, False)


@router.post(ITEM + "/restore", status_code=204)
async def restore_version(rid: UUID, vid: UUID, db: Session, student: Student) -> None:
    await service.change_trash(db, student.id, rid, vid, True)
