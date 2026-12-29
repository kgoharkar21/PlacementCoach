"""Synchronous provider contracts. Only adapters know how to load weights."""

import asyncio
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.errors import PublicError


class EmbeddingProvider(Protocol):
    model_id: str
    dimensions: int

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...
    def embed_query(self, query: str) -> list[float]: ...


@dataclass(frozen=True)
class Evidence:
    chunk_id: UUID
    text: str


class Quote(BaseModel):
    model_config = ConfigDict(extra="forbid")
    chunk_id: UUID
    text: str = Field(min_length=1, max_length=5000)


class Completion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    quotes: list[Quote] = Field(max_length=5)


class LLMProvider(Protocol):
    def generate_answer(
        self, instructions: str, query: str, evidence: list[Evidence]
    ) -> Completion: ...


class StructuredProvider(Protocol):
    def classify_lines(
        self, instructions: str, lines: list[str], labels: list[str]
    ) -> str: ...


@dataclass(frozen=True)
class Providers:
    embedding: EmbeddingProvider | None = None
    llm: LLMProvider | None = None


class InterviewProvider(StructuredProvider, Protocol):
    def structured(
        self, instructions: str, records: dict, schema: dict, budget: int
    ) -> str: ...


class TransientError(Exception):
    """An adapter can explicitly indicate a safe retry."""


T = TypeVar("T")


async def invoke(fn: Callable[..., T], *args: object) -> T:
    for attempt in range(2):
        try:
            async with asyncio.timeout(65):
                return await asyncio.to_thread(fn, *args)
        except TransientError:
            if not attempt:
                await asyncio.sleep(0.15)
                continue
            break
        except Exception:  # noqa: BLE001 - redact adapter errors and input
            break
    raise PublicError(
        503, "provider_failed", "Local model unavailable. Try again later."
    )


def vectors(
    batch: Sequence[Sequence[float]], count: int, dimensions: int
) -> list[list[float]]:
    try:
        if len(batch) == count and all(
            len(v) == dimensions
            and all(
                isinstance(x, (int, float))
                and not isinstance(x, bool)
                and math.isfinite(x)
                and abs(x) < 1e15
                for x in v
            )
            and math.hypot(*v) > 1e-12
            for v in batch
        ):
            return [list(v) for v in batch]
    except (TypeError, ValueError, OverflowError):
        pass
    raise PublicError(502, "invalid_embedding", "Invalid embedding response.")
