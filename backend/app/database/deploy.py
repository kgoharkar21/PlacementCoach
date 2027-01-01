"""One-shot staging migration. Never give the web process owner credentials."""

import os
import re

from alembic import command
from alembic.config import Config

from app.core.config import load_settings
from app.database.connection import create_db_engine


def migrate() -> None:
    settings = load_settings()
    url = settings.postgres
    secret = os.environ["RUNTIME_PASSWORD"]
    if (
        not settings.deployed
        or url.username != "pilot_owner"
        or url.database != "pilot"
        or secret == url.password
        or not all(
            re.fullmatch("[0-9a-f]{64}", value)
            for value in (secret, url.password or "")
        )
    ):
        raise RuntimeError("Invalid migration configuration")
    config = Config("alembic.ini")
    engine = create_db_engine(settings)
    try:
        with engine.begin() as db:
            if not db.exec_driver_sql(
                "SELECT pg_try_advisory_xact_lock(804321)"
            ).scalar_one():
                raise RuntimeError("Another migration is running")
            config.attributes["connection"] = db
            db.exec_driver_sql("SET LOCAL statement_timeout = '120s'")
            db.exec_driver_sql("SET LOCAL lock_timeout = '10s'")
            command.upgrade(config, "head")
            command.check(config)
            if not db.exec_driver_sql(
                "SELECT 1 FROM pg_roles WHERE rolname='pilot_runtime'"
            ).scalar():
                db.exec_driver_sql("CREATE ROLE pilot_runtime LOGIN")
            elif db.exec_driver_sql("""
                SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication
                       OR rolbypassrls OR NOT rolcanlogin
                       OR EXISTS (SELECT FROM pg_auth_members WHERE member=oid_role.oid)
                       OR EXISTS (SELECT FROM pg_class WHERE relowner=oid_role.oid)
                FROM pg_roles AS oid_role WHERE rolname='pilot_runtime'
            """).scalar_one():
                raise RuntimeError("Unexpected privileges on the runtime role")
            # Send only a PostgreSQL verifier in DDL. Passwords never enter SQLAlchemy SQL.
            driver = db.connection.driver_connection
            verifier = driver.pgconn.encrypt_password(
                secret.encode(), b"pilot_runtime", b"scram-sha-256"
            )
            from psycopg import sql

            with driver.cursor() as cur:
                cur.execute(
                    sql.SQL("ALTER ROLE pilot_runtime PASSWORD {}").format(
                        sql.Literal(verifier.decode())
                    )
                )
            # This is a dedicated staging database. Reset inherited as well as
            # direct grants before applying the runtime allowlist on every upgrade.
            db.exec_driver_sql(
                "REVOKE ALL ON DATABASE pilot FROM PUBLIC, pilot_runtime"
            )
            db.exec_driver_sql("GRANT CONNECT ON DATABASE pilot TO pilot_runtime")
            db.exec_driver_sql(
                "REVOKE CREATE ON SCHEMA public FROM PUBLIC, pilot_runtime"
            )
            db.exec_driver_sql("GRANT USAGE ON SCHEMA public TO pilot_runtime")
            db.exec_driver_sql(
                "REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC, pilot_runtime"
            )
            db.exec_driver_sql("GRANT SELECT ON alembic_version TO pilot_runtime")
            db.exec_driver_sql(
                "GRANT SELECT, INSERT ON resume_quizzes, quiz_attempts, resume_unlocks, "
                "skill_gaps, application_events, messages, interview_answers TO pilot_runtime"
            )
            db.exec_driver_sql(
                "GRANT SELECT, INSERT, UPDATE (last_login, hashed_password) ON auth_users TO pilot_runtime"
            )
            db.exec_driver_sql(
                "GRANT SELECT, INSERT, UPDATE ON student_profiles, resumes, resume_versions, "
                "documents, job_descriptions, job_matches, learning_plans, learning_tasks, "
                "tailored_resumes, interview_sessions, interview_practice, agent_runs TO pilot_runtime"
            )
            db.exec_driver_sql(
                "GRANT SELECT, INSERT, UPDATE, DELETE ON auth_sessions, document_chunks, "
                "applications, conversations TO pilot_runtime"
            )
            db.exec_driver_sql(
                "GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO pilot_runtime"
            )
    finally:
        engine.dispose()


if __name__ == "__main__":
    try:
        migrate()
    except Exception:  # noqa: BLE001 - suppress connection and role details
        raise SystemExit(
            "Migration failed. Check configuration, schema and role permissions offline."
        ) from None
