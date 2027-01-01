import json
import logging
import re
from io import BytesIO
from uuid import uuid4

import pytest
from app.core.config import Settings
from app.core.operations import LIMIT, log
from app.main import create_app
from app.rag.providers import Providers
from fastapi.testclient import TestClient
from pydantic import ValidationError
from pypdf import PdfWriter
from pypdf.annotations import Link
from sqlalchemy import text

from tests.database import isolated_database
from tests.test_accounts import AUTH, HEADERS, sign_in
from tests.test_career import Advisor, ask, chat, key
from tests.test_rag import FakeEmbedding
from tests.test_resumes import upload


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    with isolated_database():
        config = Settings(
            app_env="test",
            resume_storage_dir=tmp_path_factory.mktemp("ops"),
            cors_origins=[HEADERS["Origin"]],
            rag_embedding_provider="disabled",
            rag_llm_provider="disabled",
        )
        app = create_app(config, providers=Providers(FakeEmbedding(), Advisor()))
        with TestClient(app, base_url="https://testserver", headers=HEADERS) as c:
            yield c


def test_private_route_inventory(client):
    client.cookies.clear()
    count = 0
    for path, methods in client.app.openapi()["paths"].items():
        if path in {"/api/v1/health", "/api/v1/ready"}:
            continue
        url = re.sub(r"\{[^}]+\}", str(uuid4()), path)
        for method in methods:
            if method != "get":
                assert (
                    client.request(
                        method, url, headers={"Origin": "https://untrusted.example"}
                    ).status_code
                    == 403
                ), (method, path)
            if path not in {AUTH + "/register", AUTH + "/login"}:
                assert client.request(method, url).status_code == 401, (method, path)
                count += 1
    assert count > 60


def test_deployment_validation(tmp_path, monkeypatch):
    monkeypatch.delenv("RUNTIME_PASSWORD", raising=False)
    args = {
        "app_env": "staging",
        "cors_origins": ["https://pilot.example"],
        "resume_storage_dir": tmp_path,
        "rag_embedding_provider": "local",
        "rag_llm_provider": "local",
        "database_url": f"postgresql://runtime:{uuid4().hex}@db/pilot",
    }
    assert create_app(Settings(**args)).openapi_url is None
    for env in ("staging", "production"):
        owner = Settings(
            **(
                args
                | {
                    "app_env": env,
                    "database_url": f"postgresql://pilot_owner:{uuid4().hex}@db/pilot",
                }
            )
        )
        with pytest.raises(RuntimeError, match="Migration credentials"):
            create_app(owner)
    monkeypatch.setenv("RUNTIME_PASSWORD", uuid4().hex)
    with pytest.raises(RuntimeError, match="Migration credentials"):
        create_app(Settings(**args))
    for change in (
        {"rag_dimensions": 768},
        {"cors_origins": ["http://pilot.example"]},
        {"resume_storage_dir": ""},
        {"rag_llm_provider": "disabled"},
        {"database_url": "postgresql://db/pilot"},
    ):
        with pytest.raises(ValidationError):
            Settings(**(args | change))


def test_ready(client, monkeypatch, tmp_path):
    path = "/api/v1/ready"
    assert client.get(path).json() == {
        "database": "ready",
        "storage": "ready",
        "embedding": "disabled",
        "llm": "disabled",
    }
    with client.app.state.engine.begin() as db:
        db.execute(text("UPDATE alembic_version SET version_num='stale'"))
    try:
        assert client.get(path).status_code == 503
    finally:
        with client.app.state.engine.begin() as db:
            db.execute(text("UPDATE alembic_version SET version_num='0009_career'"))
    monkeypatch.setattr(
        client.app.state.settings, "resume_storage_dir", tmp_path / "missing"
    )
    monkeypatch.setattr(client.app.state.settings, "rag_llm_provider", "local")
    monkeypatch.setattr("app.api.routes.health.WEIGHTS", tmp_path)
    response = client.get(path)
    assert (
        response.status_code == 503
        and response.json()["storage"] == response.json()["llm"] == "unavailable"
    )
    assert str(tmp_path) not in response.text


def test_events_redact_input(client, caplog):
    @client.app.get("/probe/{identifier}")
    def fail(identifier: str) -> None:
        raise ValueError(identifier)

    marker = uuid4().hex
    with caplog.at_level(logging.INFO, logger=log.name):
        result = client.get(
            "/probe/" + marker + "?q=" + marker, headers={"x-request-id": marker}
        )
    assert result.status_code == 500 and marker not in result.text
    events = [json.loads(r.message) for r in caplog.records if r.name == log.name]
    assert marker not in str(events)
    assert events[-1]["request_id"] == result.headers["x-request-id"]
    assert events[-1]["route"] == "/probe/{identifier}" and events[-1]["failed"]


def test_run_events_correlate_without_content_or_duplicate_execution(client, caplog):
    sign_in(client)
    path = chat(client) + "/messages"
    marker = uuid4().hex
    body = key(question="Which skills are on my resume? " + marker)
    with caplog.at_level(logging.INFO, logger=log.name):
        first = client.post(path, json=body)
        replay = client.post(path, json=body)
    assert first.status_code == replay.status_code == 202
    assert first.json()["id"] == replay.json()["id"]
    events = [json.loads(r.message) for r in caplog.records if r.name == log.name]
    assert marker not in str(events) and body["request_id"] not in str(events)
    steps = [event for event in events if event["event"] == "career_run"]
    assert [event["status"] for event in steps] == [
        "retrieving",
        "generating",
        "completed",
    ]
    assert {event["run_id"] for event in steps} == {first.json()["id"]}
    assert {event["request_id"] for event in steps} == {first.headers["x-request-id"]}
    assert first.headers["x-request-id"] != replay.headers["x-request-id"]


def test_body_limits_and_throttling(client):
    path = AUTH + "/login"
    assert client.post(path, content=b"x" * (LIMIT + 1)).status_code == 413
    assert (
        client.post(
            path,
            headers={"content-type": "application/json"},
            content=iter([b"x" * LIMIT, b"x"]),
        ).status_code
        == 413
    )
    creds = sign_in(client)
    for _ in range(9):
        client.app.state.admission.check("login", creds["email"], 10)
    denied = client.post(path, json=creds)
    assert denied.status_code == 429 and denied.headers["retry-after"] == "60"
    sign_in(client)


def test_no_embedding_with_empty_library(client):
    sign_in(client)
    embed = client.app.state.indexer.providers.embedding
    before = embed.queries
    answer = ask(client, chat(client), "What Python skills are on my resume?")
    assert answer["items"][-1]["scope"] == "missing"
    assert embed.queries == before


def test_pdf_annotation_actions(client):
    sign_in(client)
    for url, status in (("https://example.org", 201), ("javascript:void(0)", 422)):
        writer = PdfWriter()
        writer.add_blank_page(300, 300)
        writer.add_annotation(0, Link(rect=(1, 2, 3, 4), url=url))
        content = BytesIO()
        writer.write(content)
        response = upload(client, content.getvalue())
        assert response.status_code == status
        if status == 422:
            assert response.json()["code"] == "active_content"


def test_expiry_and_separate_budgets(monkeypatch):
    from app.core.errors import PublicError
    from app.core.operations import Admission

    now = 0
    monkeypatch.setattr("app.core.operations.monotonic", lambda: now)
    admission = Admission()
    admission.check("login", "student", 1)
    admission.check("register", "student", 1)
    admission.check("login", "other", 1)
    now = 59
    with pytest.raises(PublicError) as exc:
        admission.check("login", "student", 1)
    assert exc.value.status == 429
    now = 60
    admission.check("login", "student", 1)
    assert len(admission.windows) == 1


def test_failed_inference_clears_state(monkeypatch):
    import sys
    from types import SimpleNamespace

    from app.rag.local import Qwen
    from app.rag.providers import Evidence

    resets = []

    def fail(*args, **kwargs):
        raise ValueError("generation failed")

    llm = Qwen()
    llm.__dict__["model"] = SimpleNamespace(
        tokenize=lambda *a, **k: [1],
        create_completion=fail,
        reset=lambda: resets.append(True),
    )
    monkeypatch.setitem(
        sys.modules,
        "llama_cpp",
        SimpleNamespace(
            LlamaGrammar=SimpleNamespace(from_json_schema=lambda *a, **k: None)
        ),
    )
    with pytest.raises(ValueError, match="generation failed"):
        llm.generate_answer("test", "test", [Evidence(uuid4(), "test data")])
    assert resets == [True]


def test_explicit_feedback_excludes_tracker_and_match(client):
    from app.services.career import intents

    from tests.test_career import add
    from tests.test_interviews import finish, start

    sign_in(client)
    add(client, status="Interview")
    thread = chat(client)
    question = "Show my interview feedback"
    assert intents(question) == {"interview"}
    assert {"interview", "application"} <= intents(
        "Compare my interview feedback and applications"
    )
    assert ask(client, thread, question)["items"][-1]["scope"] == "missing"
    path = start(client)
    assert finish(client, path)["status"] == "completed"
    reply = ask(client, thread, question)["items"][-1]
    assert [ref["kind"] for ref in reply["citations"]] == ["interview"]
    assert "Practice score" in reply["content"]
