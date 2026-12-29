"""Two short graphs around a durable, deterministic answer loop."""

import asyncio
import logging
from datetime import UTC, datetime
from itertools import pairwise
from typing import TypedDict, cast
from uuid import UUID

from app.core.errors import PublicError
from app.rag import study
from app.rag.ingest import Indexer
from app.rag.providers import InterviewProvider
from app.repositories import interviews as repo
from app.schemas.interviews import Planned, Review, Run
from app.services import interview_feedback as grading
from app.services import interview_questions as writer
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)


class State(TypedDict, total=False):
    owner: UUID
    run: Run
    context: writer.Context
    slots: list[writer.Slot]
    refs: dict[str, UUID]
    plan: list[Planned]
    reviews: list[Review]


class InterviewWorkflow:
    def __init__(self, engine: Indexer) -> None:
        self.engine = engine
        self.capacity = asyncio.Semaphore(2)
        self.provider = cast(InterviewProvider | None, engine.providers.llm)
        planning: StateGraph[State, None, State, State] = StateGraph(State)
        planning.add_node("retrieve", self.retrieve)
        planning.add_node("generate", self.generate)
        planning.add_node("publish", self.publish)
        for a, b in pairwise([START, "retrieve", "generate", "publish", END]):
            planning.add_edge(a, b)
        self.planning = planning.compile()
        evaluation: StateGraph[State, None, State, State] = StateGraph(State)
        evaluation.add_node("assess", self.assess)
        evaluation.add_node("finalize", self.finalize)
        for a, b in pairwise([START, "assess", "finalize", END]):
            evaluation.add_edge(a, b)
        self.evaluation = evaluation.compile()

    async def step(self, state: State, stage: str, **values: object) -> None:
        async with self.engine.sessions() as db:
            await repo.step(db, state["owner"], state["run"], stage, **values)

    async def retrieve(self, state: State) -> State:
        await self.step(state, "retrieving")
        async with self.engine.sessions() as db:
            ctx = await repo.context(db, self.engine, state["owner"], state["run"])
        slots = writer.slots(state["run"], ctx)
        topics = list(dict.fromkeys(slot.subject.topic for slot in slots))
        refs = await study.retrieve(self.engine, state["owner"], topics)
        if len(refs) < len(topics):
            ctx.note += " Some topics have no matching approved study note."
        return {"context": ctx, "slots": slots, "refs": refs}

    async def generate(self, state: State) -> State:
        await self.step(state, "planning")
        return {
            "plan": await writer.generate(
                state["run"],
                state["context"],
                state["slots"],
                state["refs"],
                self.provider,
            )
        }

    async def publish(self, state: State) -> State:
        run = state["run"]
        writer.validate(state["plan"], run)
        async with self.engine.sessions() as db:
            if (
                run.profile_at
                and (await repo.profile_lock(db, state["owner"])).updated_at
                != run.profile_at
            ):
                raise repo.conflict()
            if run.match_id:
                await repo.check_source(
                    db, state["owner"], run.match_id, state["context"].indexed_at
                )
            await repo.step(
                db,
                state["owner"],
                run,
                "ready",
                status="in_progress",
                plan=[q.model_dump(mode="json") for q in state["plan"]],
                context_note=state["context"].note,
                started_at=datetime.now(UTC),
            )
        return {}

    async def assess(self, state: State) -> State:
        owner, run = state["owner"], state["run"]
        await self.step(state, "assessing")
        async with self.engine.sessions() as db:
            row = await repo.get(db, owner, run.id, plan=True)
            pairs = await repo.transcript(db, owner, row)
            refs = await study.citations(
                db,
                self.engine,
                owner,
                {q.resource_id for q, _ in pairs if q.resource_id},
            )
        reviews = []
        for q, a in pairs:
            note = refs.get(q.resource_id) if q.resource_id else None
            excerpt = (
                note.excerpt
                if note and study.relevant(note, q.topic) and writer.safe(note.excerpt)
                else None
            )
            reviews.append(
                await grading.evaluate(
                    self.provider, q, a.id, a.body, run.difficulty, excerpt
                )
            )
            await self.step(state, "assessing", evaluated=len(reviews))
        return {"plan": [q for q, _ in pairs], "reviews": reviews}

    async def finalize(self, state: State) -> State:
        result = grading.aggregate(state["plan"], state["reviews"])
        await self.step(
            state,
            "ready",
            status="completed",
            rubric=grading.VERSION,
            comparison=repo.signature(state["run"]),
            score=result.summary.score,
            result=result.model_dump(mode="json"),
            completed_at=datetime.now(UTC),
        )
        return {}

    async def execute(self, owner: UUID, run: Run) -> None:
        state: State = {"owner": owner, "run": run}
        creating = run.status == "creating"
        graph = self.planning if creating else self.evaluation
        try:
            async with asyncio.timeout(150 if creating else 600), self.capacity:
                with tracing_context(enabled=False):
                    await graph.ainvoke(state, config=RunnableConfig(recursion_limit=6))
            return
        except TimeoutError:
            code = "timeout"
        except SQLAlchemyError:
            code = "database_failed"
        except PublicError as exc:
            code = (
                "provider_failed" if exc.code == "provider_failed" else "source_changed"
            )
        except Exception:  # noqa: BLE001 - private graph and provider data
            code = "invalid_output"
        logger.warning("Interview run %s failed (%s)", run.run_id, code)
        try:
            await self.step(state, "failed", status="failed", error_code=code)
        except (SQLAlchemyError, PublicError):
            logger.warning("Interview run %s no longer writable", run.run_id)
