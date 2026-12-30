from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.routes.jobs import Page
from app.core.identity import Session, Student, check_origin
from app.repositories import applications as repo
from app.schemas import applications as s
from app.schemas.jobs import Listing

router = APIRouter(
    prefix="/applications", tags=["Applications"], dependencies=[Depends(check_origin)]
)


@router.post("", status_code=201)
async def create(body: s.Create, db: Session, student: Student) -> s.Record:
    return await repo.create(db, student.id, body)


@router.get("")
async def overview(
    db: Session, student: Student, filters: Annotated[s.Filters, Query()]
) -> s.Overview:
    return await repo.overview(db, student.id, filters)


@router.get("/summary")
async def totals(db: Session, student: Student) -> s.Totals:
    return await repo.totals(db, student.id)


@router.get("/choices/{kind}")
async def choices(
    kind: Literal["jobs", "versions"], db: Session, student: Student, page: Page = 1
) -> Listing[s.Choice]:
    return await repo.choices(db, student.id, kind, page)


@router.get("/{aid}")
async def detail(aid: UUID, db: Session, student: Student) -> s.Record:
    return await repo.view(db, await repo.get(db, student.id, aid))


@router.patch("/{aid}")
async def edit(aid: UUID, body: s.Update, db: Session, student: Student) -> s.Record:
    return await repo.change(db, student.id, aid, body)


@router.delete("/{aid}", status_code=204)
async def remove(
    aid: UUID, db: Session, student: Student, revision: Annotated[int, Query(ge=1)]
) -> None:
    row = await repo.get(db, student.id, aid, lock=True)
    if row.revision != revision:
        raise repo.changed()
    await db.delete(row)
    await db.commit()


@router.get("/{aid}/events")
async def events(
    aid: UUID, db: Session, student: Student, page: Page = 1
) -> Listing[s.Event]:
    return await repo.events(db, student.id, aid, page)


@router.post("/{aid}/events", status_code=201)
async def append(
    aid: UUID, body: s.Milestone, db: Session, student: Student
) -> s.Record:
    return await repo.change(db, student.id, aid, body)


@router.post("/{aid}/review")
async def review(
    aid: UUID, body: s.RequestKey, db: Session, student: Student
) -> s.Review:
    return await repo.review(db, student.id, aid, body.request_id)


@router.post("/{aid}/accept")
async def accept(
    aid: UUID, body: s.Approval, db: Session, student: Student
) -> s.Record:
    return await repo.change(db, student.id, aid, body)
