"""Run the account browser suite against disposable PostgreSQL and a local build."""

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import urlopen

from tests.database import isolated_database
from tests.sample_pdf import pdf

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"


def job_app():
    """Explicit opt-in to the installed models for the separate matching journey."""
    from app.main import create_app
    from app.rag.local import MiniLM, Qwen
    from app.rag.providers import Providers

    return create_app(providers=Providers(MiniLM(), Qwen()))


def run() -> None:
    jobs = "--jobs" in sys.argv
    interviews = "--interviews" in sys.argv
    career = "--career" in sys.argv
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm or not (FRONTEND / ".next/BUILD_ID").exists():
        raise SystemExit(
            "Install dependencies and run npm run build in frontend first."
        )
    browser_env = {**os.environ, "API_INTERNAL_URL": "http://127.0.0.1:8100"}
    browser_env.pop("DATABASE_URL", None)
    with isolated_database(), TemporaryDirectory() as storage:
        sample = Path(storage) / "sample.pdf"
        sample.write_bytes(pdf())
        browser_env["TEST_RESUME_PATH"] = str(sample)
        browser_env["TEST_INTERVIEWS"] = "1" if interviews else "0"
        browser_env["TEST_CAREER"] = "1" if career else "0"
        browser_env["TEST_JOBS"] = "1" if jobs else "0"
        env = {
            **os.environ,
            "APP_ENV": "test",
            "RESUME_STORAGE_DIR": str(Path(storage) / "uploads"),
            "SESSION_LIFETIME_SECONDS": "900"
            if interviews or career
            else "300"
            if jobs
            else "25",
            "CORS_ORIGINS": '["http://127.0.0.1:3100"]',
        }
        server = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "tests.browser:job_app"
                if jobs or interviews or career
                else "app.main:create_app",
                "--factory",
                "--port",
                "8100",
                "--host",
                "127.0.0.1",
                "--log-level",
                "warning",
            ],
            env=env,
        )
        try:
            # Allow a cold Windows import on a busy workstation. Only a real
            # database health check releases the browser suite.
            deadline = time.monotonic() + 120
            while time.monotonic() < deadline:
                if server.poll() is not None:
                    raise RuntimeError("Test API exited before startup")
                try:
                    with urlopen(
                        "http://127.0.0.1:8100/api/v1/health", timeout=1
                    ) as response:
                        if b"connected" in response.read():
                            break
                except URLError:
                    pass
                time.sleep(0.3)
            else:
                raise RuntimeError("Test API failed to start")
            subprocess.run(
                [npm, "run", "test:accounts"], cwd=FRONTEND, env=browser_env, check=True
            )
        finally:
            server.terminate()
            server.wait(timeout=15)


if __name__ == "__main__":
    run()
