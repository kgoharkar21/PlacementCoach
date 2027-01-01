"""Isolated local rehearsal of Compose migration and runtime roles. Never use an existing cluster."""

import os
import secrets
import shutil
import socket
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import psycopg
from app.database.deploy import migrate
from app.main import create_app
from fastapi.testclient import TestClient

from tests.release import journey
from tests.test_accounts import HEADERS, ME


def rehearse(directory: Path, port: int, password: str) -> None:
    runtime = secrets.token_hex(32)
    origin = "https://pilot.example"
    with psycopg.connect(
        host="127.0.0.1",
        port=port,
        dbname="postgres",
        user="pilot_owner",
        password=password,
        autocommit=True,
    ) as db:
        db.execute("CREATE DATABASE pilot")
    private = directory / "private"
    private.mkdir(mode=0o700)
    os.environ.update(
        APP_ENV="staging",
        DATABASE_URL=f"postgresql://pilot_owner:{password}@127.0.0.1:{port}/pilot",
        RUNTIME_PASSWORD=runtime,
        CORS_ORIGINS=f'["{origin}"]',
        RESUME_STORAGE_DIR=str(private),
        RAG_EMBEDDING_PROVIDER="local",
        RAG_LLM_PROVIDER="local",
    )
    migrate()
    # Rehearse drift from a previous release in this disposable cluster.
    with psycopg.connect(
        host="127.0.0.1",
        port=port,
        dbname="pilot",
        user="pilot_owner",
        password=password,
    ) as admin:
        admin.execute("GRANT UPDATE ON resume_unlocks TO PUBLIC")
        admin.execute("GRANT CREATE ON SCHEMA public TO pilot_runtime")
    migrate()
    print("Clean migration and repeat passed", flush=True)
    os.environ.pop("RUNTIME_PASSWORD")
    os.environ["DATABASE_URL"] = (
        f"postgresql://pilot_runtime:{runtime}@127.0.0.1:{port}/pilot"
    )
    with psycopg.connect(
        host="127.0.0.1",
        port=port,
        dbname="pilot",
        user="pilot_runtime",
        password=runtime,
    ) as db:
        assert db.execute("SELECT version_num FROM alembic_version").fetchall() == [
            ("0009_career",)
        ]
        assert db.execute(
            "SELECT has_schema_privilege('public','CREATE')"
        ).fetchone() == (False,)
        assert db.execute(
            "SELECT has_database_privilege('pilot','CREATE,TEMP'), "
            "has_column_privilege('auth_users','is_superuser','UPDATE')"
        ).fetchone() == (False, False)
        for table in (
            "alembic_version",
            "resume_quizzes",
            "quiz_attempts",
            "resume_unlocks",
        ):
            assert db.execute(
                "SELECT has_table_privilege(%s,'UPDATE,DELETE,TRUNCATE')", (table,)
            ).fetchone() == (False,)
    print("Runtime privileges passed", flush=True)
    with TestClient(
        create_app(), base_url=origin, headers={**HEADERS, "Origin": origin}
    ) as client:
        assert client.get("/docs").status_code == 404
        assert set(client.get("/api/v1/ready").json().values()) == {"ready"}
        journey(client)
        assert client.get(ME).is_success
        assert client.post("/api/v1/auth/logout").is_success
        assert client.get(ME).status_code == 401
    print("Staging startup, local models, readiness and session passed", flush=True)


def main() -> None:
    init = shutil.which("initdb")
    control = shutil.which("pg_ctl")
    if not init or not control or not __debug__:
        raise RuntimeError(
            "Use a local PostgreSQL 17 installation with pgvector and enable assertions"
        )
    with TemporaryDirectory() as tmp:
        directory = Path(tmp)
        data = directory / "cluster"
        password = secrets.token_hex(32)
        pwfile = directory / "init"
        pwfile.write_text(password + "\n", encoding="utf8")
        pwfile.chmod(0o600)
        subprocess.run(
            [
                init,
                "-D",
                data,
                "-U",
                "pilot_owner",
                "--locale=C",
                "--encoding=UTF8",
                "--auth=scram-sha-256",
                f"--pwfile={pwfile}",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        pwfile.unlink()
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        cmd = [control, "-D", str(data), "-w", "-t", "120"]
        subprocess.run(
            [
                *cmd,
                "-l",
                directory / "postgres.log",
                "-o",
                f"-h 127.0.0.1 -p {port}",
                "start",
            ],
            check=True,
        )
        try:
            rehearse(directory, port, password)
        finally:
            subprocess.run([*cmd, "stop"], check=True)


if __name__ == "__main__":
    main()
