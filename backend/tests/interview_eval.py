"""Explicit opt-in CPU smoke and workload measurements. Only emit timings and counts."""

import asyncio
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import uuid4

from app.core.config import Settings
from app.main import create_app
from app.rag.local import MiniLM, Qwen
from app.rag.providers import Providers
from app.schemas.interviews import Planned
from app.services.interview_feedback import evaluate
from fastapi.testclient import TestClient
from sqlalchemy import event

from tests.database import isolated_database
from tests.test_accounts import HEADERS, sign_in
from tests.test_learning import NOTE, NOTES

ROOT = "/api/v1/interviews"


async def contrast() -> None:
    """Detect collapsed ratings on a fixed, synthetic pair. Never print the answers."""
    provider = Qwen()
    question = Planned(
        id=uuid4(),
        text="For the Data Analyst role, explain a core principle behind SQL. What problem does it solve? Use plain language and a small example.",
        category="technical",
        topic="SQL",
        source="Selected focus",
        guidance="Look for explain reasoning on SQL. Use plain language and a small example.",
    )
    totals = []
    for body in (
        "SQL is a declarative language. You say which rows you want instead of writing a loop. For example, SELECT name FROM customers WHERE city = 'Pune' returns the names of customers in Pune.",
        "My favorite weekend activity is listening to stories about animals.",
    ):
        review = await evaluate(provider, question, uuid4(), body, "beginner", None)
        assert review.confidence == "low"
        totals.append(sum(review.scores.values()))
    print("SQL example and unrelated response, out of 10", totals)
    assert totals[0] > totals[1], "Coach did not distinguish the relevant answer"


def main() -> None:
    usage = []
    with isolated_database(), TemporaryDirectory() as tmp:
        app = create_app(
            Settings(
                app_env="test",
                cors_origins=[HEADERS["Origin"]],
                resume_storage_dir=Path(tmp),
            ),
            providers=Providers(MiniLM(), Qwen(usage.append)),
        )
        with TestClient(app, headers=HEADERS, base_url="https://testserver") as client:
            sign_in(client)
            assert client.post(NOTES, json=NOTE).is_success
            count = 0

            @event.listens_for(
                app.state.sessions.kw["bind"].sync_engine, "before_cursor_execute"
            )
            def track(*args):
                nonlocal count
                count += 1

            def measure(label, start, before):
                print(
                    label,
                    round((perf_counter() - start) * 1000, 1),
                    "ms",
                    count - before,
                    "SQL",
                    flush=True,
                )

            execute = app.state.interviews.execute

            async def timed(owner, run):
                measure("admit " + run.status, t0, n)
                start, before = perf_counter(), count
                await execute(owner, run)
                measure(run.status, start, before)

            app.state.interviews.execute = timed
            t0, n = perf_counter(), count
            run = client.post(
                ROOT,
                json={
                    "request_id": str(uuid4()),
                    "role": "Backend developer",
                    "kind": "mixed",
                    "difficulty": "beginner",
                    "focus": ["Docker"],
                },
            )
            assert run.status_code == 202
            path = run.headers["location"].removesuffix("/status")
            for i, body in enumerate(
                (
                    "Docker images bundle an app and its dependencies. A container runs an instance of an image.",
                    "I would ask a teammate to reproduce the issue, listen to their reasoning and agree on a small experiment.",
                    "I would own the API container and compare a small base image to a full distribution by measuring startup time.",
                    "I would inspect the logs and compare the running container against a working image to narrow down the failure.",
                    "I would schedule a short team review and explain what I learned from testing the Docker image.",
                )
            ):
                view = client.get(path).json()
                assert view["question"], view["run"]["error_code"]
                t0, n = perf_counter(), count
                result = client.post(
                    path + "/answers",
                    json={
                        "request_id": str(uuid4()),
                        "question_id": view["question"]["id"],
                        "body": body,
                    },
                )
                if i < 4:
                    measure("answer", t0, n)
                assert result.is_success
            status = client.get(path + "/status").json()
            assert status["status"] == "completed", (
                status["error_code"],
                status["evaluated"],
            )
            for label, url in [("history", ROOT), ("feedback", path + "/feedback")]:
                t0, n = perf_counter(), count
                data = client.get(url)
                measure(label, t0, n)
                assert data.is_success
            answers = data.json()["answers"]
            assert len(answers) == 5 and all(
                a["resource"] == NOTE["title"] for a in answers
            )
            assert 6 <= len(usage) <= 11
            print(
                "Qwen calls",
                len(usage),
                "tokens",
                sum(u["total_tokens"] for u in usage),
            )


if __name__ == "__main__":
    if "--contrast" in sys.argv:
        asyncio.run(contrast())
    else:
        main()
