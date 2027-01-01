"""Bounded planning graph. The model selects activities, never records or writes."""

import asyncio
import logging
from itertools import pairwise
from typing import TypedDict, cast
from uuid import UUID

from app.core.errors import PublicError
from app.core.operations import run_event
from app.rag import study
from app.rag.ingest import Indexer
from app.rag.providers import StructuredProvider
from app.repositories import learning as repo
from app.schemas.learning import Details, PlanSummary, Topic
from app.services import gaps, planner, roadmap
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)


class State(TypedDict, total=False):
    owner: UUID
    run: PlanSummary
    topics: list[Topic]
    references: dict[str, UUID]
    draft: list[Details]


class LearningWorkflow:
    def __init__(self, engine: Indexer) -> None:
        self.engine = engine
        self.slots = asyncio.Semaphore(2)
        graph: StateGraph[State, None, State, State] = StateGraph(State)
        graph.add_node("analyze", self.analyze)
        graph.add_node("retrieve", self.retrieve)
        graph.add_node("generate", self.generate)
        graph.add_node("validate", self.validate)
        steps = [START, "analyze", "retrieve", "generate", "validate", END]
        for a, b in pairwise(steps):
            graph.add_edge(a, b)
        self.graph = graph.compile()

    async def transition(
        self, state: State, stage: str, code: str | None = None
    ) -> None:
        async with self.engine.sessions() as db:
            await repo.transition(db, state["owner"], state["run"].id, stage, code)
            run_event("learning", state["run"].id, stage, code)

    async def analyze(self, state: State) -> State:
        run = state["run"]
        await self.transition(state, "analyzing")
        # The transaction that queued the run verified the immutable match and
        # resolved its answers. Publication rechecks visibility and answer revision.
        p = run.preferences
        topics = gaps.prioritize(state["topics"], p.goal, p)
        gaps.check_budget(p, len(topics))
        return {"topics": topics}

    async def retrieve(self, state: State) -> State:
        await self.transition(state, "retrieving")
        refs = await study.retrieve(
            self.engine, state["owner"], [t.skill for t in state["topics"]]
        )
        return {"references": refs}

    async def generate(self, state: State) -> State:
        await self.transition(state, "planning")
        p = state["run"].preferences
        topics = state["topics"]
        choices = await planner.choose(
            cast(StructuredProvider | None, self.engine.providers.llm), topics, p
        )
        return {"draft": planner.schedule(topics, p, choices, state["references"])}

    async def validate(self, state: State) -> State:
        await self.transition(state, "validating")
        run = state["run"]
        draft = state["draft"]
        roadmap.validate(draft, run.preferences)
        if [t.topic for t in draft[: len(state["topics"])]] != state["topics"]:
            raise ValueError("Incomplete draft")
        async with self.engine.sessions() as db:
            await repo.publish(db, state["owner"], run, draft)
            run_event("learning", run.id, "ready")
        return {}

    async def execute(self, owner: UUID, run: PlanSummary, topics: list[Topic]) -> None:
        state: State = {"owner": owner, "run": run, "topics": topics}
        try:
            async with asyncio.timeout(240), self.slots:
                with tracing_context(enabled=False):
                    await self.graph.ainvoke(
                        state, config=RunnableConfig(recursion_limit=6)
                    )
            return
        except TimeoutError:
            code = "timeout"
        except SQLAlchemyError:
            code = "database_failed"
        except PublicError as exc:
            code = (
                exc.code
                if exc.code in {"provider_failed", "invalid_plan", "learning_conflict"}
                else "source_changed"
            )
        except Exception:  # noqa: BLE001 - never expose provider or graph data
            code = "invalid_output"
        logger.warning("Learning run %s failed (%s)", run.id, code)
        try:
            await self.transition(state, "failed", code)
        except (SQLAlchemyError, PublicError):
            logger.warning("Learning run %s could not record failure", run.id)
