"""Provision a fresh database for each test run. Only drop the one we created."""

from collections.abc import Iterator
from contextlib import contextmanager
from uuid import uuid4

from alembic import command
from alembic.config import Config
from app.core.config import load_settings
from sqlalchemy import create_engine


@contextmanager
def isolated_database(*, migrate: bool = True) -> Iterator[str]:
    import os

    base = load_settings().postgres
    if base.host not in {"127.0.0.1", "localhost", "::1"} or base.query:
        raise RuntimeError(
            "Use a loopback PostgreSQL test server without URL overrides."
        )
    name = "careerpilot_test_" + uuid4().hex
    admin = create_engine(base, isolation_level="AUTOCOMMIT", hide_parameters=True)
    url = base.set(database=name).render_as_string(hide_password=False)
    previous = os.environ.get("DATABASE_URL")
    with admin.connect() as connection:
        connection.exec_driver_sql(f'CREATE DATABASE "{name}"')
        try:
            os.environ["DATABASE_URL"] = url
            if migrate:
                config = Config("alembic.ini")
                command.upgrade(config, "head")
                command.check(config)
                command.downgrade(config, "0001_foundation")
                migration = create_engine(url, hide_parameters=True)
                try:
                    with migration.begin() as db:
                        config.attributes["connection"] = db
                        command.upgrade(config, "head")
                        command.check(config)
                finally:
                    migration.dispose()
            yield url
        finally:
            if previous is None:
                os.environ.pop("DATABASE_URL", None)
            else:
                os.environ["DATABASE_URL"] = previous
            connection.exec_driver_sql(f'DROP DATABASE "{name}" WITH (FORCE)')
    admin.dispose()
