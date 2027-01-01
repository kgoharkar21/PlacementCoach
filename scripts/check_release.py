"""Offline release checks. Report file names and categories only, never matching data."""

import re
import subprocess
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "frontend/.next"
PATTERNS = {
    "private key": rb"-----BEGIN (?:[A-Z0-9]+ )?PRIVATE KEY-----",
    "provider token": rb"(?:AKIA[A-Z0-9]{16}|gh[pousr]_[a-zA-Z0-9]{30,}|sk-(?:proj-)?[A-Za-z0-9_-]{32,})",
    "database credential": rb"postgres(?:ql)?(?:\+[\w]+)?://[\w.-]+:[^@\s$<{}]{8,}@",
    "public credential": rb"NEXT_PUBLIC_\w*(?:SECRET|PASSWORD|TOKEN|PRIVATE|DATABASE_URL|API_KEY)",
    "configured secret": rb"(?im)^\s*(?:SECRET_KEY|RUNTIME_PASSWORD|POSTGRES_PASSWORD|LLM_API_KEY)[ \t]*=[ \t]*['\x22]?[a-z0-9_+-]{12,}",
}
PRIVATE = (
    b"answer_key",
    b"correct_id",
    b"<|im_start|>",
    b"source_lines",
    b"RESUME_STORAGE_DIR",
)


def main() -> None:
    if not (BUILD / "BUILD_ID").is_file():
        raise SystemExit("Run a production build before scanning.")
    secrets = {
        value.encode()
        for filename in ("backend/.env", "infra/.env")
        for name, value in dotenv_values(ROOT / filename, interpolate=False).items()
        if name
        in {"DATABASE_URL", "POSTGRES_PASSWORD", "RUNTIME_PASSWORD", "SECRET_KEY"}
        and value
        and len(value) >= 12
    }
    files = (
        subprocess.check_output(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=ROOT,
        )
        .decode()
        .split("\0")
    )
    paths = [ROOT / f for f in files if f and (ROOT / f).is_file()]
    bundles = [
        p
        for folder in ("static", "server")
        for p in (BUILD / folder).rglob("*")
        if p.is_file()
    ]
    if not all(
        any(p.is_relative_to(BUILD / folder) for p in bundles)
        for folder in ("static", "server")
    ):
        raise SystemExit("Incomplete build.")
    failed = False
    for path in paths + bundles:
        if path.is_symlink():
            raise SystemExit("Inspect symlink before scanning.")
        data = path.read_bytes()
        issues = [
            label for label, pattern in PATTERNS.items() if re.search(pattern, data)
        ]
        if any(secret in data for secret in secrets):
            issues.append("local credential")
        # The quiz regression explicitly asserts absence of the key field.
        if path == ROOT / "frontend/account-tests/jobs.spec.ts":
            data = data.replace(b".not.toMatch(/answer_key|correct|explanation/)", b"")
        if path.is_relative_to(ROOT / "frontend") and any(
            marker in data for marker in PRIVATE
        ):
            issues.append("backend-only marker")
        if issues:
            failed = True
            print(path.relative_to(ROOT), ", ".join(issues))
    print(len(paths), "repository files and", len(bundles), "generated files scanned")
    if failed:
        raise SystemExit("Inspect flagged files privately.")


if __name__ == "__main__":
    main()
