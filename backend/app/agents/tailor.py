"""Finite, non-traced extractive workflow. Only the finalizer can publish."""

import asyncio
import logging
from datetime import datetime
from itertools import pairwise
from typing import TypedDict, cast
from uuid import UUID

from app.core.errors import PublicError
from app.core.operations import run_event
from app.rag.ingest import Indexer
from app.rag.providers import StructuredProvider
from app.repositories import tailor as repo
from app.schemas.jobs import Report, Snapshot
from app.schemas.tailor import Block, Content, Layout, Run
from app.services import exports, quiz, tailor
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)


class State(TypedDict, total=False):
    owner: UUID
    run: Run
    layout: Layout
    report: Report
    snapshot: Snapshot
    indexed_at: datetime
    catalog: list[Block]
    styles: dict[int, tailor.Style]
    draft: list[Block]
    content: Content


class TailorWorkflow:
    def __init__(self, engine: Indexer, store: exports.Store):
        self.engine = engine
        self.store = store
        self.slots = asyncio.Semaphore(2)
        builder: StateGraph[State, None, State, State] = StateGraph(State)
        builder.add_node("load", self.load)
        builder.add_node("match", self.match)
        builder.add_node("write", self.write)
        builder.add_node("validate", self.validate)
        for a, b in pairwise([START, "load", "match", "write", "validate", END]):
            builder.add_edge(a, b)
        self.graph = builder.compile()

    async def stage(self, state: State, name: str, code: str | None = None) -> None:
        async with self.engine.sessions() as db:
            await repo.stage(db, state["owner"], state["run"], name, code)
            run_event("tailor", state["run"].id, name, code)

    async def load(self, state: State) -> State:
        await self.stage(state, "analyzing")
        async with self.engine.sessions() as db:
            report, snapshot, data, parsed, pages, indexed_at = await repo.inputs(
                db, self.engine, state["owner"], state["run"].match_id
            )
        await self.stage(state, "retrieving")
        blocks = tailor.catalog(data, parsed, pages, snapshot, report)
        return {
            "report": report,
            "snapshot": snapshot.model_copy(update={"entries": []}),
            "catalog": blocks,
            "indexed_at": indexed_at,
        }

    async def match(self, state: State) -> State:
        await self.stage(state, "matching")
        selected = [
            b for b in state["catalog"] if b.section not in state["layout"].omit
        ]
        if not any(c.requirements for b in selected for c in b.claims):
            raise tailor.Unsupported
        return {"catalog": selected}

    async def write(self, state: State) -> State:
        await self.stage(state, "writing")
        provider = cast(StructuredProvider | None, self.engine.providers.llm)
        styles = await tailor.write(state["catalog"], state["report"], provider)
        return {
            "styles": styles,
            "draft": tailor.compose(
                state["catalog"], state["report"], styles, state["layout"]
            ),
        }

    async def validate(self, state: State) -> State:
        await self.stage(state, "validating")
        return {
            "content": tailor.validate(
                state["catalog"],
                state["draft"],
                state["report"],
                state["snapshot"],
                state["layout"],
                state["styles"],
            )
        }

    async def execute(self, owner: UUID, run: Run, layout: Layout) -> None:
        state: State = {"owner": owner, "run": run, "layout": layout}
        manifest: dict = {}
        code = "invalid_output"
        try:
            async with asyncio.timeout(150) as deadline, self.slots:
                with tracing_context(enabled=False):
                    output = await self.graph.ainvoke(
                        state, config=RunnableConfig(recursion_limit=6)
                    )
                content = Content.model_validate(output["content"])
                questions, keys = quiz.generate(content)
                await self.stage(state, "exporting")
                code = "export_failed"
                data = await asyncio.to_thread(exports.render, content)
                # No cancellation deadline around the private file/DB handoff.
                deadline.reschedule(None)
                await asyncio.to_thread(self.store.save, data, manifest)
                async with self.engine.sessions() as db:
                    await repo.publish(
                        db,
                        owner,
                        run,
                        content,
                        questions,
                        keys,
                        manifest,
                        output["indexed_at"],
                    )
                    run_event("tailor", run.id, "ready")
            return
        except TimeoutError:
            code = "timeout"
        except tailor.Unsupported:
            code = "review_evidence"
        except PublicError as exc:
            code = {
                "provider_failed": "provider_failed",
                "export_unavailable": "export_failed",
            }.get(exc.code, "source_changed")
        except SQLAlchemyError:
            code = "database_failed"
        except Exception:  # noqa: BLE001 - never expose raw inference, document or renderer errors
            logger.warning("Tailor run %s stopped", run.id)
        try:
            await self.stage(state, "failed", code)
            if manifest:
                await asyncio.to_thread(self.store.discard, manifest)
        except (PublicError, SQLAlchemyError, OSError):
            logger.warning("Tailor run %s needs reconciliation", run.id)
