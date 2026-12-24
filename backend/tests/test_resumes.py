import subprocess
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from uuid import uuid4

import pytest
from app.core.config import Settings
from app.core.errors import PublicError
from app.main import create_app
from app.services.resume_files import display_name
from app.services.resume_parser import SectionExtractor, normalize
from app.storage.resumes import LocalFiles
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from tests.database import isolated_database
from tests.sample_pdf import SAMPLE, pdf
from tests.test_accounts import HEADERS, sign_in

ROOT = "/api/v1/resumes"


@pytest.fixture(scope="module")
def client(tmp_path_factory: pytest.TempPathFactory) -> Iterator[TestClient]:
    with isolated_database():
        settings = Settings(
            app_env="test",
            cors_origins=[HEADERS["Origin"]],
            resume_storage_dir=tmp_path_factory.mktemp("private"),
            resume_max_bytes=8192,
            resume_max_pages=3,
            resume_max_chars=1200,
        )
        with TestClient(
            create_app(settings), base_url="https://testserver", headers=HEADERS
        ) as browser:
            yield browser


def upload(
    client: TestClient,
    content: bytes | None = None,
    path: str = ROOT,
    name: str = "sample.pdf",
    mime: str = "application/pdf",
):
    return client.post(
        path, files={"file": (name, pdf() if content is None else content, mime)}
    )


def paths(response) -> tuple[str, str]:
    assert response.status_code == 201, response.text
    row = response.json()
    parent = ROOT + "/" + row["resume_id"]
    return parent, parent + "/versions/" + row["id"]


def files(client: TestClient) -> set[Path]:
    return set(client.app.state.files.root.glob("*"))


def test_storage_and_normalization(tmp_path: Path) -> None:
    assert normalize("  One   two  \r\n \n\n Three\tfour ") == "One two\n\nThree four"
    store = LocalFiles(tmp_path)
    key = uuid4()
    with pytest.raises(ValueError):
        store.save(key, BytesIO(b"too large"), 3)
    assert not list(tmp_path.iterdir())
    store.save(key, BytesIO(b"abc"), 3)
    with pytest.raises(FileExistsError):
        store.save(key, BytesIO(b"abc"), 3)
    with store.open(key) as stream:
        assert stream.read() == b"abc"
    for name in [
        "..\\test.pdf",
        "C:bad.pdf",
        "bad\n.pdf",
        ".hidden.pdf",
        "../x.pdf",
        "a\u202e.pdf",
    ]:
        with pytest.raises(PublicError):
            display_name(name, "application/pdf")


def test_owner_flow_and_evidence(client: TestClient) -> None:
    sign_in(client)
    assert client.get(ROOT).json()["total"] == 0
    before = files(client)
    content = pdf(SAMPLE, "", "More awards")
    parent, item = paths(upload(client, content))
    entry = client.get(item).json()
    assert entry["status"] == "needs_review" and entry["corrections"] is None
    assert [page["page"] for page in entry["pages"]] == [1, 2, 3] and not entry[
        "pages"
    ][1]["text"]
    assert entry["extraction"]["evidence"]["achievements.1"] == [3]
    data = entry["parsed"]
    assert data["full_name"] == "Sample Student" and data["location"] == "Example City"
    assert data["email"] == "sample@example.com" and data["phone"] == "+1 555 123 4567"
    assert data["professional_links"] == ["https://github.com/example"]
    assert data["summary"] == "Builds test fixtures."
    assert data["education"] == [
        {
            "institution": "Example University",
            "degree": "B.Tech",
            "grade": "CGPA: 8.0",
            "branch": "Computing",
            "start_date": "2020",
            "end_date": "2024",
        }
    ]
    assert data["experience"] == [
        {
            "role": "Intern",
            "organization": "Sample Company",
            "responsibilities": "Wrote tests",
            "achievements": "Passed audit",
            "start_date": "May 2023",
            "end_date": "July 2023",
        }
    ]
    assert data["technical_skills"] == ["SQL", "Git"] and data[
        "programming_languages"
    ] == ["Python"]
    assert data["frameworks_tools"] == ["FastAPI"] and data["other_skills"] == [
        "Writing"
    ]
    assert data["projects"] == [
        {
            "title": "Library",
            "description": "Lists books",
            "technologies": "SQLite",
            "contributions": "Built index",
            "achievements": "Won prize",
        }
    ]
    assert data["certifications"] == [
        {"name": "Testing", "issuer": "Demo", "date": "2024"}
    ]
    assert "storage_id" not in entry and "user_id" not in entry
    (stored,) = files(client) - before
    assert stored.name != "sample.pdf" and stored.read_bytes() == content
    assert client.get("/" + stored.name).status_code == 404
    for invalid in [
        {"email": "x"},
        {"phone": "abc"},
        {"projects": [{}]},
        {"user_id": str(uuid4())},
        {"education": "fake"},
        {"summary": "a" * 12001},
        {},
    ]:
        assert (
            client.put(
                item + "/extracted-data", json={"data": invalid, "confirm": True}
            ).status_code
            == 422
        )
    for confirmed in [False, True, False]:
        result = client.put(
            item + "/extracted-data",
            json={"data": dict(data, full_name="Verified Name"), "confirm": confirmed},
        ).json()
        assert result["corrected_at"] and bool(result["confirmed_at"]) == confirmed
        assert result["status"] == ("ready" if confirmed else "needs_review")
    reread = client.get(item).json()
    assert reread["corrections"]["full_name"] == "Verified Name"
    assert reread["parsed"] == data and reread["pages"] == entry["pages"]
    preview = client.get(item + "/preview")
    assert preview.content == content and "no-store" in preview.headers["cache-control"]
    assert preview.headers["content-type"] == "application/pdf"
    assert client.get(parent).json()["latest"]["id"] == entry["id"]


def test_library_query_shape_and_concurrent_versions(client: TestClient) -> None:
    sign_in(client)
    assert client.get(ROOT + "/limits").json() == {"max_bytes": 8192, "max_pages": 3}
    parent, _ = paths(upload(client))
    engine = client.app.state.sessions.kw["bind"].sync_engine

    def list_queries() -> int:
        statements = []

        def observe(conn, cursor, statement, parameters, context, executemany):
            if "resumes" in statement or "resume_versions" in statement:
                statements.append(statement)

        event.listen(engine, "before_cursor_execute", observe)
        try:
            result = client.get(ROOT)
            assert result.status_code == 200
            assert all(
                "resume_versions.pages" not in sql
                and "resume_versions.parsed" not in sql
                for sql in statements
            )
            return len(statements)
        finally:
            event.remove(engine, "before_cursor_execute", observe)

    assert list_queries() == 2
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(lambda _: upload(client, path=parent + "/versions"), range(2))
        )
    assert sorted(r.json()["number"] for r in results) == [2, 3]
    for _ in range(2):
        paths(upload(client))
    assert list_queries() == 2
    assert client.get(ROOT).json()["total"] == 3


def test_history_and_trash(client: TestClient) -> None:
    sign_in(client)
    before = files(client)
    parent, first = paths(upload(client))
    other, _ = paths(upload(client))
    assert other != parent
    history = parent + "/versions"
    _, second = paths(upload(client, pdf(""), history))
    assert [v["number"] for v in client.get(history).json()] == [2, 1]
    for page in [1, 2]:
        result = client.get(ROOT, params={"page_size": 1, "page": page}).json()
        assert result["total"] == 2 and len(result["items"]) == 1
        assert "pages" not in result["items"][0]["latest"]
    assert client.delete(second).status_code == 204
    assert client.get(second + "/preview").status_code == 404
    assert client.get(parent).json()["latest"]["number"] == 1
    assert client.delete(first).status_code == 409
    assert upload(client, path=history).json()["number"] == 3
    assert client.delete(parent).status_code == 204
    assert (
        client.get(ROOT).json()["total"] == 1
        and client.get(ROOT + "?trash=true").json()["total"] == 1
    )
    assert client.get(first).status_code == client.get(history).status_code == 404
    assert (
        client.get(first + "/preview").status_code == 404
        and len(files(client) - before) == 4
    )
    assert client.post(parent + "/restore").status_code == 204
    assert client.get(second).status_code == 404
    assert client.post(second + "/restore").status_code == 204
    assert client.get(parent).json()["version_count"] == 3
    scan = client.get(second).json()
    assert scan["status"] == "needs_review" and scan["extraction"]["insufficient_text"]
    assert (
        not any(scan["parsed"].values())
        and client.get(first).json()["parsed"]["full_name"]
    )
    assert (
        client.put(
            second + "/extracted-data",
            json={"data": {"full_name": "Sample"}, "confirm": True},
        ).json()["status"]
        == "needs_review"
    )


def test_access_boundaries(client: TestClient) -> None:
    sign_in(client)
    parent, item = paths(upload(client))
    assert (
        client.delete(parent, headers={"origin": "https://other.invalid"}).status_code
        == 403
    )
    client.cookies.clear()
    assert (
        upload(client).status_code == 401
        and client.get(item + "/preview").status_code == 401
    )
    sign_in(client)
    assert (
        client.get(ROOT).json()["total"]
        == client.get(ROOT + "?trash=true").json()["total"]
        == 0
    )
    assert client.get(ROOT + "/limits?rid=" + parent.split("/")[-1]).status_code == 404
    for path in [parent, parent + "/versions", item, item + "/preview"]:
        assert client.get(path).status_code == 404
    for path in [parent, item]:
        assert (
            client.delete(path).status_code
            == client.post(path + "/restore").status_code
            == 404
        )
    assert upload(client, path=parent + "/versions").status_code == 404
    assert client.post(item + "/retry").status_code == 404
    assert (
        client.put(
            item + "/extracted-data",
            json={"data": {"full_name": "Foreign"}, "confirm": True},
        ).status_code
        == 404
    )
    assert (
        client.post(
            ROOT,
            data={"user_id": str(uuid4())},
            files={"file": ("sample.pdf", pdf(), "application/pdf")},
        ).status_code
        == 400
    )


def test_rejected_documents(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    sign_in(client)
    before = files(client)
    for name, mime, body, status, code in [
        ("bad.pdf", "text/plain", pdf(), 415, "pdf_only"),
        ("x.doc", "application/pdf", pdf(), 415, "pdf_only"),
        ("../test.pdf", "application/pdf", pdf(), 422, "invalid_filename"),
        ("x.pdf", "application/pdf", b"x" * 8193, 413, "file_too_large"),
        ("x.pdf", "application/pdf", b"x" * 20000, 413, "file_too_large"),
        ("x.pdf", "application/pdf", b"spoof", 422, "invalid_pdf"),
        (
            "x.pdf",
            "application/pdf",
            b"%PDF-1.3 private-marker\n%%EOF",
            422,
            "invalid_pdf",
        ),
        ("x.pdf", "application/pdf", pdf(active=True), 422, "active_content"),
        ("x.pdf", "application/pdf", pdf(encrypted=True), 422, "encrypted_pdf"),
        ("x.pdf", "application/pdf", pdf("", "", "", ""), 422, "too_many_pages"),
        ("x.pdf", "application/pdf", pdf("z" * 1201), 422, "too_much_text"),
    ]:
        result = upload(client, body, name=name, mime=mime)
        assert result.status_code == status and result.json()["code"] == code, (
            result.text
        )
        assert (
            "private-marker" not in result.text + caplog.text
            and "sample@example.com" not in result.text + caplog.text
        )
        assert str(client.app.state.files.root) not in result.text
    assert files(client) == before and client.get(ROOT).json()["total"] == 0


def test_failed_fields_and_retry(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    sign_in(client)
    with monkeypatch.context() as patch:
        patch.setattr(SectionExtractor, "extract", lambda *_: {"education": "invalid"})
        _, item = paths(upload(client, pdf("Experience\nRole: Software Engineer")))
        assert client.get(item).json()["status"] == "failed"
    draft = client.post(item + "/retry").json()
    assert (
        draft["status"] == "needs_review"
        and draft["parsed"]["experience"][0]["organization"] is None
    )
    assert not draft["parsed"]["technical_skills"]
    assert client.post(item + "/retry").status_code == 409


def test_timeout_and_transaction_cleanup(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    sign_in(client)
    before = files(client)

    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("private-marker", 1)

    with monkeypatch.context() as patch:
        patch.setattr(subprocess, "run", timeout)
        assert upload(client).json()["code"] == "parser_limit"
    original = AsyncSession.commit
    calls = 0

    async def fail_commit(session):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise SQLAlchemyError("private-marker")
        await original(session)

    monkeypatch.setattr(AsyncSession, "commit", fail_commit)
    result = upload(client)
    assert result.status_code == 503 and "private-marker" not in result.text
    assert files(client) == before and client.get(ROOT).json()["total"] == 0
