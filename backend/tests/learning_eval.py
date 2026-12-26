"""Offline, synthetic end-to-end planner evaluation with the installed providers."""

from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from app.core.config import Settings
from app.main import create_app
from app.rag.local import MiniLM, Qwen
from app.rag.providers import Providers
from app.services import planner
from fastapi.testclient import TestClient
from sqlalchemy import event

from tests.database import isolated_database
from tests.test_accounts import HEADERS
from tests.test_learning import NOTE, NOTES, PLANS, request, start_report


def evaluate() -> None:
    with isolated_database(), TemporaryDirectory() as storage:
        cfg = Settings(
            app_env="test",
            cors_origins=[HEADERS["Origin"]],
            resume_storage_dir=Path(storage),
        )
        usage: list[dict] = []
        app = create_app(cfg, providers=Providers(MiniLM(), Qwen(usage.append)))
        with TestClient(app, base_url="https://testserver", headers=HEADERS) as client:
            _, url, _ = start_report(client)
            assert client.post(NOTES, json=NOTE).is_success
            usage.clear()
            statements = []
            engine = app.state.sessions.kw["bind"].sync_engine

            def count(*args):
                statements.append(1)

            event.listen(engine, "before_cursor_execute", count)

            def measure(label, fn):
                statements.clear()
                start = perf_counter()
                response = fn()
                print(
                    label,
                    round(1000 * (perf_counter() - start), 2),
                    "ms",
                    len(statements),
                    "SQL",
                )
                assert response.is_success, response.status_code
                return response.json()

            initial = measure("gaps", lambda: client.get(url))
            assert [t["skill"] for t in initial["topics"]] == ["docker"]
            data = client.post(
                url + "/confirm", json={"requirement_id": "R3", "answer": "learn"}
            ).json()
            body = request(data)
            original = planner.choose

            async def timed(*args):
                start = perf_counter()
                result = await original(*args)
                print("planner", round(1000 * (perf_counter() - start), 2), "ms")
                return result

            with patch.object(planner, "choose", timed):
                run = measure("generate", lambda: client.post(PLANS, json=body))
            path = PLANS + "/" + run["id"]
            detail = measure("read", lambda: client.get(path))
            assert detail["plan"]["stage"] == "ready", detail["plan"]["error_code"]
            tasks = [t for w in detail["weeks"] for t in w["tasks"]]
            assert [t["details"]["topic"]["skill"] for t in tasks] == [
                "docker",
                "rust",
            ] * 2
            assert all(
                t["details"]["minutes"] <= 60 and t["details"]["criteria"]
                for t in tasks
            )
            refs = [t["details"]["resource"] for t in tasks]
            assert (
                all(not r or r["title"] == NOTE["title"] for r in refs) and not refs[1]
            )
            assert client.post(path + "/approve", json={"revision": 1}).is_success
            updated = measure(
                "complete",
                lambda: client.put(
                    path + "/tasks/" + tasks[0]["id"],
                    json={"revision": 2, "action": "complete"},
                ),
            )
            assert updated["progress"]["percent"] == 25
            print(
                "weeks",
                len(detail["weeks"]),
                "tasks",
                len(tasks),
                "minutes",
                detail["progress"]["minutes"],
                "cited",
                sum(bool(r) for r in refs),
                "usage",
                usage,
            )
            event.remove(engine, "before_cursor_execute", count)


if __name__ == "__main__":
    evaluate()
