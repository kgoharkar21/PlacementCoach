"""Bounded, private, single-pass analysis. Each node has only its named operation."""

import asyncio
import logging
from datetime import UTC, datetime
from typing import TypedDict, cast
from uuid import UUID

from app.core.errors import PublicError
from app.core.operations import run_event
from app.models import Document, JobMatch, Resume, ResumeVersion
from app.rag.ingest import Indexer
from app.rag.providers import StructuredProvider
from app.rag.retrieval import search_version
from app.rag.sources import visible
from app.repositories import jobs
from app.schemas.jobs import Extraction, Job, Report, Run, Snapshot, Stage
from app.schemas.rag import Hit
from app.services.jd import ReviewNeeded, analyze
from app.services.matching import compare, query_for
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context
from sqlalchemy import select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import undefer

logger = logging.getLogger(__name__)


class State(TypedDict, total=False):
    owner: UUID
    run: Run
    jd: Job
    facts: Snapshot
    extraction: Extraction
    hits: dict[str, list[Hit]]
    report: Report


class JobWorkflow:
    def __init__(self, engine: Indexer) -> None:
        self.engine = engine
        self.slots = asyncio.Semaphore(2)
        builder: StateGraph[State, None, State, State] = StateGraph(State)
        builder.add_node("jd", self.extract)
        builder.add_node("resume", self.retrieve)
        builder.add_node("compare", self.match)
        builder.add_node("persist", self.persist)
        for a, b in [
            (START, "jd"),
            ("jd", "resume"),
            ("resume", "compare"),
            ("compare", "persist"),
            ("persist", END),
        ]:
            builder.add_edge(a, b)
        self.graph = builder.compile()

    async def stage(self, state: State, status: Stage, code: str | None = None) -> None:
        r = state["run"]
        async with self.engine.sessions() as db:
            stmt = update(JobMatch).where(
                JobMatch.user_id == state["owner"],
                JobMatch.id == r.id,
                JobMatch.job_id == r.job_id,
                JobMatch.completed_at.is_(None),
            )
            if status == "analyzing":
                stmt = stmt.where(JobMatch.status == "queued")
            result = await db.scalar(
                stmt.values(
                    status=status,
                    error_code=code,
                    completed_at=datetime.now(UTC) if code else None,
                ).returning(JobMatch.id)
            )
            if not result:
                raise jobs.stale()
            await db.commit()
            run_event("job", r.id, status, code)

    async def extract(self, state: State) -> State:
        await self.stage(state, "analyzing")
        r = state["run"]
        async with self.engine.sessions() as db:
            row = await jobs.run(db, state["owner"], r.job_id, r.id, full=True)
            job = Job.model_validate(row.jd_snapshot)
            facts = Snapshot.model_validate(row.facts)
        llm = cast(StructuredProvider | None, self.engine.providers.llm)
        return {"jd": job, "facts": facts, "extraction": await analyze(job, llm)}

    async def retrieve(self, state: State) -> State:
        await self.stage(state, "retrieving")
        r = state["run"]
        async with self.engine.sessions() as db:
            hits = await search_version(
                db,
                self.engine,
                state["owner"],
                r.resume_id,
                r.resume_version_id,
                [query_for(req) for req in state["extraction"].requirements],
            )
        return {"hits": hits}

    async def match(self, state: State) -> State:
        await self.stage(state, "matching")
        return {
            "report": await asyncio.to_thread(
                compare,
                state["extraction"],
                state["facts"],
                state["hits"],
                self.engine.cfg.rag_context_tokens,
            )
        }

    async def persist(self, state: State) -> State:
        await self.stage(state, "validating")
        r, owner, report = state["run"], state["owner"], state["report"]
        async with self.engine.sessions() as db:
            # Serialize completion against deletion, review changes, expiry and re-index.
            await jobs.job(db, owner, r.job_id, lock=True)
            doc = await db.scalar(
                select(Document)
                .join(ResumeVersion, Document.source_version_id == ResumeVersion.id)
                .join(Resume)
                .where(
                    *visible(owner),
                    Resume.id == r.resume_id,
                    ResumeVersion.id == r.resume_version_id,
                    ResumeVersion.confirmed_at == state["facts"].confirmed_at,
                )
                .with_for_update()
            )
            if not doc or self.engine.status(doc).status != "indexed":
                raise jobs.stale()
            row = await db.scalar(
                select(JobMatch)
                .options(undefer(JobMatch.facts))
                .where(
                    JobMatch.user_id == owner,
                    JobMatch.id == r.id,
                    JobMatch.job_id == r.job_id,
                    JobMatch.status == "validating",
                )
                .with_for_update()
            )
            if not row:
                raise jobs.stale()
            if any(
                q.source not in state["jd"].description_text or q.text not in q.source
                for q in report.overview.requirements
            ):
                raise ReviewNeeded
            await jobs.verify(db, self.engine, owner, row, report, saving=True)
            row.result = report.model_dump(mode="json")
            row.status = "completed"
            row.completed_at = datetime.now(UTC)
            await db.commit()
            run_event("job", r.id, "completed")
        return {}

    async def execute(self, owner: UUID, run: Run) -> None:
        state: State = {"owner": owner, "run": run}
        try:
            async with asyncio.timeout(150), self.slots:
                with tracing_context(enabled=False):
                    await self.graph.ainvoke(
                        state, config=RunnableConfig(recursion_limit=6)
                    )
            return
        except ReviewNeeded:
            code = "clarify_jd"
        except TimeoutError:
            code = "timeout"
        except PublicError as exc:
            code = (
                exc.code
                if exc.code
                in {
                    "llm_unavailable",
                    "provider_failed",
                    "invalid_embedding",
                    "embedding_unavailable",
                }
                else "source_changed"
            )
        except SQLAlchemyError:
            code = "database_failed"
        except Exception:  # noqa: BLE001 - never log graph state or raw provider errors
            code = "analysis_failed"
        logger.warning("Job run %s failed (%s)", run.id, code)
        try:
            await self.stage(
                state, "needs_review" if code == "clarify_jd" else "failed", code
            )
        except (PublicError, SQLAlchemyError):
            logger.warning("Job run %s could not record failure", run.id)
