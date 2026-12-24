"""Install only the pinned PostgreSQL 17 extension into the project-local Windows distribution."""

from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

LOCAL = Path(__file__).resolve().parents[1] / ".local"
NATIVE = LOCAL / "node_modules/@embedded-postgres/windows-x64/native"
ARCHIVE = LOCAL / "vector.v1.0.0-pg17.zip"
EXPECTED = "aba1dedaf452e5accbb1e12231c06c318e392f8873591343f6e38c6b17f3a316"


def install() -> None:
    if (
        not (NATIVE / "bin/postgres.exe").exists()
        or (LOCAL / "pgdata/PG_VERSION").read_text().strip() != "17"
    ):
        raise SystemExit(
            "Initialize the Windows project database on PostgreSQL 17 first."
        )
    if sha256(ARCHIVE.read_bytes()).hexdigest() != EXPECTED:
        raise SystemExit(
            "Unexpected pgvector archive. Check the Windows setup instructions."
        )
    with ZipFile(ARCHIVE) as package:
        for member in (
            "lib/vector.dll",
            "share/extension/vector--1.0.0.sql",
            "share/extension/vector.control",
        ):
            destination = NATIVE / member
            data = package.read(member)
            if destination.exists() and destination.read_bytes() == data:
                continue
            with destination.open("xb") as output:
                output.write(data)
    print("Verified pgvector 1.0.0 files for the project-local PG17 server.")


if __name__ == "__main__":
    install()
