"""One retrieval pass and at most one generation step. No model tools or writes."""

import asyncio
import re
from uuid import UUID

from app.core.errors import PublicError
from app.rag.ingest import Indexer
from app.repositories import career as repo
from app.repositories import career_sources as sources
from app.schemas.applications import Run
from app.services import career
from sqlalchemy.exc import SQLAlchemyError


class CareerWorkflow:
    def __init__(self, engine: Indexer) -> None:
        self.engine = engine
        self.slots = asyncio.Semaphore(2)

    async def execute(
        self, owner: UUID, run: Run, question: str, previous: str
    ) -> None:
        try:
            async with asyncio.timeout(180), self.slots:
                await self.respond(owner, run, question, previous)
            return
        except TimeoutError:
            code = "timeout"
        except PublicError:
            code = "provider_failed"
        except ValueError:
            code = "invalid_output"
        except Exception:  # noqa: BLE001 - redact private inputs and provider errors
            code = "unavailable"
        try:
            async with self.engine.sessions() as db:
                await repo.step(db, owner, run, "failed", error=code)
        except SQLAlchemyError:
            # A database outage is recovered by interrupted-run expiry.
            return

    async def respond(
        self, owner: UUID, run: Run, question: str, previous: str
    ) -> None:
        q = question
        if previous and re.search(
            r"^(what about|and |tell me more|why\b|how about|explain that|what next)",
            q,
            re.IGNORECASE,
        ):
            q = previous[:240] + " / " + q
        general = bool(career.GENERAL.search(q) and not career.PRIVATE.search(q))
        permitted = career.safe(q) and not re.search(
            r"\b(send|contact|submit|apply for me|delete|update my|other users?|recruiter response|salary)\b",
            q,
            re.IGNORECASE,
        )
        async with self.engine.sessions() as db:
            if not await repo.step(db, owner, run, "retrieving"):
                return
            facts = []
            if permitted and not general:
                facts = await sources.retrieve(db, self.engine, owner, q)
            if not await repo.step(db, owner, run, "generating"):
                return
        if permitted and (general or facts) and not self.engine.providers.llm:
            raise PublicError(503, "provider_failed", "Model unavailable.")
        answer = await career.generate(
            self.engine.providers.llm, q, facts, general and permitted
        )
        async with self.engine.sessions() as db:
            valid = await sources.authorized(db, self.engine, owner, answer.citations)
            if any(not sources.allowed(r, valid) for r in answer.citations):
                await repo.step(db, owner, run, "failed", error="source_changed")
                return
            await repo.step(db, owner, run, "completed", answer=answer)
