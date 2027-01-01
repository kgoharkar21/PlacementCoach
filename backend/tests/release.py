"""Offline full-stack API exercise and paired recovery drill on two disposable databases."""

import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from alembic import command
from alembic.config import Config
from app.core.config import Settings
from app.main import create_app
from app.rag.local import MiniLM, Qwen, warm_up
from app.rag.providers import Providers
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url

from tests import test_interviews as interviews
from tests import test_jobs as jobs
from tests import test_learning as learning
from tests import test_tailor as tailor
from tests.database import isolated_database
from tests.sample_pdf import pdf
from tests.test_accounts import AUTH, HEADERS, ME, sign_in
from tests.test_career import APPS, DAY, add, ask, chat, key
from tests.test_resumes import paths, upload


def database_tool(url: str, command_name: str, *arguments: str) -> None:
    target = make_url(url)
    if (
        not target.database
        or not target.database.startswith("careerpilot_test_")
        or target.host not in {"127.0.0.1", "localhost", "::1"}
        or target.query
    ):
        raise RuntimeError("Only disposable local databases are supported")
    variables = {
        "PGHOST": target.host,
        "PGPORT": str(target.port or 5432),
        "PGUSER": target.username,
        "PGDATABASE": target.database,
        "PGPASSWORD": target.password or "",
        "PGCONNECT_TIMEOUT": "5",
    }
    executable = shutil.which(command_name)
    if not executable:
        raise RuntimeError(f"Install {command_name} on PATH")
    result = subprocess.run(
        [executable, "--no-password", *arguments],
        env={
            **{
                k: v
                for k, v in os.environ.items()
                if k in {"PATH", "SYSTEMROOT", "TEMP", "TMP"}
            },
            **variables,
        },
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=120,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(f"{command_name} failed ({result.returncode})")


def student(storage: Path, providers: Providers) -> TestClient:
    config = Settings(
        app_env="test", cors_origins=[HEADERS["Origin"]], resume_storage_dir=storage
    )
    return TestClient(
        create_app(config, providers=providers),
        base_url="https://testserver",
        headers=HEADERS,
    )


def journey(client: TestClient) -> dict:
    login = sign_in(client)
    assert client.put(ME, json={"college": "Test College"}).is_success
    parent, item = paths(
        upload(
            client,
            pdf(
                "Skills: Python\nProjects\nTitle: Tool\nTechnologies: Flask\nExperience\nResponsibilities: Wrote tests"
            ),
        )
    )
    parsed = client.get(item).json()["parsed"]
    assert client.put(
        item + "/extracted-data", json={"confirm": True, "data": parsed}
    ).is_success
    job = client.post(
        jobs.ROOT, json={"description_text": jobs.JD, "company": "Example"}
    ).json()["id"]
    version = {
        "resume_id": parent.split("/")[-1],
        "resume_version_id": item.split("/")[-1],
    }
    match = jobs.launch(client, jobs.ROOT + "/" + job, key(revision=1, **version))
    assert client.get(match).json()["status"] == "completed"
    mid = match.split("/")[-1]
    gaps = learning.REPORTS + "/" + mid
    assert client.post(learning.NOTES, json=learning.NOTE).is_success
    assert client.get(gaps).json()["topics"]
    data = client.post(
        gaps + "/confirm", json={"requirement_id": "R3", "answer": "learn"}
    ).json()
    plan = learning.generate(client, learning.request(data))
    assert client.get(plan).json()["weeks"][0]["tasks"]
    approved_plan = client.post(plan + "/approve", json={"revision": 1}).json()
    task = approved_plan["weeks"][0]["tasks"][0]["id"]
    completion = client.put(
        plan + "/tasks/" + task,
        json={"revision": approved_plan["plan"]["revision"], "action": "complete"},
    )
    assert completion.json()["progress"]["completed"] == 1
    print("Profile, confirmed PDF, match, gaps and approved plan passed", flush=True)
    scope = dict(job_id=job, match_id=mid, **version)
    path = tailor.start(client, scope)
    assert not client.get(path + "/preview").json()["unlocked"]
    tailor.downloads(client, path, False)
    for score in (3, 4):
        attempt = client.post(
            path + "/attempts", json=tailor.submission(client, path, score)
        ).json()
        assert attempt["score"] == score and attempt["passed"] == (score == 4)
        tailor.downloads(client, path, score == 4)
    vid = path.split("/")[-1]
    other = tailor.start(client, scope, parent_id=vid)
    tailor.downloads(client, other, False)
    print("Locked preview, 3/5, 4/5 and new version passed", flush=True)
    practice = interviews.start(client, match_id=mid, kind="mixed")
    run = interviews.finish(
        client,
        practice,
        body="I would compare Docker image sizes and test the container before releasing a change.",
    )
    assert run["status"] == "completed", run["error_code"]
    print("Interview completed", flush=True)
    assert len(client.get(practice + "/feedback").json()["answers"]) == 5
    tracker = add(client, job_id=job, version_id=vid, deadline=str(DAY))
    assert client.patch(
        tracker,
        json=key(
            revision=1,
            status="Interview",
            rounds=[{"name": "Technical", "scheduled": str(DAY)}],
        ),
    ).is_success
    review = client.post(tracker + "/review", json=key()).json()
    assert not client.get(tracker).json()["next_action"]
    action = review["suggestion"]["action"]
    approved = client.post(
        tracker + "/accept", json=key(run_id=review["run"]["id"], action=action)
    )
    assert approved.json()["next_action"] == action
    thread = chat(client)
    for question, kind in (
        ("What Python skills are on my resume?", "resume"),
        ("Show my interview feedback", "interview"),
    ):
        history = ask(client, thread, question)
        assert history["latest"]["status"] == "completed", history["latest"][
            "error_code"
        ]
        answer = history["items"][-1]
        print(
            "Expected",
            kind,
            "received",
            answer["scope"],
            [c["kind"] for c in answer["citations"]],
            flush=True,
        )
        assert any(c["kind"] == kind for c in answer["citations"])
    assert client.get(APPS + "/summary").json()["interviews"] == 1
    print("Interview, tracker, approval, citations and dashboard passed", flush=True)
    return {
        "login": login,
        "item": item,
        "path": path,
        "other": other,
        "tracker": tracker,
        "thread": thread,
        "practice": practice,
        "plan": plan,
    }


def main() -> None:
    import asyncio

    if not __debug__:
        raise RuntimeError("Release checks require assertions")
    start = perf_counter()
    providers = Providers(MiniLM(), Qwen())
    asyncio.run(warm_up(providers))
    with TemporaryDirectory() as directory, isolated_database() as source:
        root = Path(directory)
        with student(root / "private", providers) as client:
            saved = journey(client)
        archive = root / "data.dump"
        database_tool(source, "pg_dump", "--format=custom", "--file", str(archive))
        shutil.copytree(root / "private", root / "backup")
        print("Paired backup created", flush=True)
        with isolated_database(migrate=False) as destination:
            database_tool(
                destination,
                "pg_restore",
                "--exit-on-error",
                "--single-transaction",
                "--no-owner",
                "--no-privileges",
                "--dbname",
                make_url(destination).database,
                str(archive),
            )
            command.check(Config("alembic.ini"))
            shutil.copytree(root / "backup", root / "restored")
            with student(root / "restored", providers) as restored:
                with restored.app.state.engine.begin() as db:
                    assert db.exec_driver_sql("DELETE FROM auth_sessions").rowcount >= 1
                assert restored.get("/api/v1/ready").is_success
                assert restored.post(AUTH + "/login", json=saved["login"]).is_success
                assert restored.get(ME).json()["college"] == "Test College"
                assert restored.get(saved["item"] + "/preview").content.startswith(
                    b"%PDF-"
                )
                tailor.downloads(restored, saved["path"], True)
                tailor.downloads(restored, saved["other"], False)
                assert restored.get(saved["plan"]).json()["progress"]["completed"] == 1
                assert restored.get(saved["practice"] + "/feedback").is_success
                assert restored.get(saved["thread"]).json()["items"][-1]["citations"]
                assert restored.get(saved["tracker"]).json()["next_action"]
                assert restored.get(APPS + "/summary").json()["interviews"] == 1
        print(
            "Recovery passed",
            archive.stat().st_size,
            "archive bytes",
            round(perf_counter() - start, 1),
            "seconds",
        )


if __name__ == "__main__":
    main()
