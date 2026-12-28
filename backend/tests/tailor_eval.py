"""Run one synthetic match through the real local model and private exports."""

from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import uuid4

from app.core.config import Settings
from app.main import create_app
from app.rag.local import MiniLM, Qwen
from app.rag.providers import Providers
from fastapi.testclient import TestClient
from sqlalchemy import event

from tests.database import isolated_database
from tests.test_accounts import HEADERS
from tests.test_tailor import ROOT, source, submission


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
            scope = source(client)
            usage.clear()
            statements = []

            def count(*args):
                statements.append(1)

            event.listen(
                app.state.sessions.kw["bind"].sync_engine,
                "before_cursor_execute",
                count,
            )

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
                    len(response.content),
                    "bytes",
                )
                assert response.is_success, response.status_code
                return response

            run = measure(
                "generate",
                lambda: client.post(ROOT, json=dict(scope, request_id=str(uuid4()))),
            ).json()
            path = ROOT + "/" + run["id"]
            state = client.get(path + "/status").json()
            assert state["stage"] == "ready", state["error_code"]
            preview = measure("preview", lambda: client.get(path + "/preview")).json()
            print(
                "verified fields", preview["content"]["supported"], "model usage", usage
            )
            measure("quiz", lambda: client.get(path + "/quiz"))
            body = submission(client, path, 4)
            assert measure(
                "attempt", lambda: client.post(path + "/attempts", json=body)
            ).json()["unlocked"]
            for fmt in ("pdf", "docx"):
                measure(fmt, lambda fmt=fmt: client.get(path + "/download/" + fmt))


if __name__ == "__main__":
    evaluate()
