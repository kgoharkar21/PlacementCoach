"""Optional Windows x64 development cluster, for machines without Docker."""

import argparse
import subprocess
import tempfile
from pathlib import Path

import psycopg
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".local"
BIN = LOCAL / "node_modules/@embedded-postgres/windows-x64/native/bin"
DATA = LOCAL / "pgdata"
CTL = [BIN / "pg_ctl.exe", "-D", DATA]


def start() -> None:
    password = dotenv_values(ROOT / "backend/.env").get("POSTGRES_PASSWORD")
    if not password:
        raise SystemExit("Run scripts/setup_env.py first.")
    if not (DATA / "PG_VERSION").exists():
        with tempfile.TemporaryDirectory() as temp:
            pwfile = Path(temp) / "init"
            pwfile.write_text(password + "\n", encoding="utf-8")
            subprocess.run(
                [
                    BIN / "initdb.exe",
                    "-D",
                    DATA,
                    "-U",
                    "careerpilot",
                    "--encoding=UTF8",
                    "--locale=C",
                    "--auth=scram-sha-256",
                    f"--pwfile={pwfile}",
                ],
                check=True,
            )
    if subprocess.run([*CTL, "status"], check=False).returncode:
        subprocess.run(
            [
                *CTL,
                "-l",
                LOCAL / "postgres.log",
                "-o",
                "-h 127.0.0.1 -p 5432",
                "-w",
                "start",
            ],
            check=True,
        )
    with psycopg.connect(
        host="127.0.0.1",
        port=5432,
        user="careerpilot",
        dbname="postgres",
        password=password,
        autocommit=True,
        connect_timeout=5,
    ) as conn:
        if not conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = 'careerpilot'"
        ).fetchone():
            conn.execute("CREATE DATABASE careerpilot")
    print("Local PostgreSQL ready on 127.0.0.1:5432")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "stop"])
    args = parser.parse_args()
    if not (BIN / "pg_ctl.exe").exists():
        raise SystemExit(
            "Install the local PostgreSQL binaries as described in README.md."
        )
    if args.action == "start":
        start()
    else:
        subprocess.run([*CTL, "-w", "stop"], check=True)
