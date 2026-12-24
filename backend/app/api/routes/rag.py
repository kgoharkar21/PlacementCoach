"""Authenticated evidence API. No public model, arbitrary file or user selectors."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request, Response

from app.core.errors import PublicError
from app.core.identity import Session, Student, check_origin
from app.rag.grounding import answer
from app.rag.ingest import Indexer
from app.rag.retrieval import citation, search
from app.rag.sources import document
from app.schemas.rag import Answer, Batch, Results, Search, SourceChunk, Status

router = APIRouter(
    prefix="/rag", tags=["Private retrieval"], dependencies=[Depends(check_origin)]
)


def get_engine(request: Request) -> Indexer:
    return request.app.state.indexer


Engine = Annotated[Indexer, Depends(get_engine)]


@router.get("/documents/{document_id}/status")
async def status(
    document_id: UUID, db: Session, student: Student, engine: Engine
) -> Status:
    return engine.status(await document(db, student.id, document_id))


@router.post("/documents/{document_id}/ingest", responses={202: {"model": Status}})
async def ingest(
    document_id: UUID,
    db: Session,
    student: Student,
    engine: Engine,
    tasks: BackgroundTasks,
    response: Response,
    reindex: bool = False,
) -> Status:
    row = await document(db, student.id, document_id)
    await (
        db.commit()
    )  # Release the request connection before scheduling worker sessions.
    if engine.providers.embedding is None:
        raise PublicError(503, "embedding_unavailable", "Embeddings are unavailable.")
    if not reindex and engine.status(row).status == "reindex_required":
        raise PublicError(409, "reindex_required", "Explicit re-indexing required.")
    if engine.needs_work(row, reindex):
        response.status_code = 202
        response.headers["Location"] = f"/api/v1/rag/documents/{document_id}/status"
        tasks.add_task(engine.run, student.id, row.id, reindex)
    return engine.status(row)


@router.post("/documents/backfill", status_code=202)
async def backfill(
    db: Session,
    student: Student,
    engine: Engine,
    tasks: BackgroundTasks,
    cursor: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=25)] = 10,
    reindex: bool = False,
) -> Batch:
    rows, next_cursor = await engine.backfill(db, student.id, cursor, limit)
    await db.commit()
    for row in rows:
        if engine.needs_work(row, reindex):
            tasks.add_task(engine.run, student.id, row.id, reindex)
    return Batch(items=[engine.status(row) for row in rows], next_cursor=next_cursor)


@router.post("/search")
async def retrieve(
    request: Search, db: Session, student: Student, engine: Engine
) -> Results:
    hits = await search(db, engine, student.id, request)
    return Results(
        hits=hits, insufficient_evidence=not hits, metric=engine.cfg.rag_metric
    )


@router.post("/query")
async def query(
    request: Search, db: Session, student: Student, engine: Engine
) -> Answer:
    return await answer(db, engine, student.id, request)


@router.get("/chunks/{chunk_id}")
async def read_chunk(
    chunk_id: UUID, db: Session, student: Student, engine: Engine
) -> SourceChunk:
    return await citation(db, engine, student.id, chunk_id)
