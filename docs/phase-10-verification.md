# Phase 10 verification record

1 January 2027 · Windows x64 · baseline `67ca0c2`. See the [results and release decision](test-results.md#phase-10-results), [installation and local startup](../README.md#start-the-application) and [private staging runbook](deployment.md). The command blocks record the checks, grouped by purpose. Run each block in PowerShell from the repository root with the following session settings. Use the existing local environment and trusted binaries. Do not print settings or use a deployed database.

```powershell
$env:PYTHONUTF8='1'
$python=(Resolve-Path backend/.venv/Scripts/python.exe).Path
$env:PATH="$PWD\.local\node_modules\@embedded-postgres\windows-x64\native\bin;$PWD\.local\phase10-tools\pgsql\bin;$env:PATH"
$env:BROWSER_CHANNEL='chrome'
$env:NEXT_TELEMETRY_DISABLED='1'
```

## Local verification

```powershell
git status -sb
git diff --stat
git rev-parse --short HEAD
backend\.venv\Scripts\python.exe scripts/local_postgres.py start
& $python scripts/download_models.py
& $python -m ruff check backend/app backend/tests backend/migrations scripts
& $python -m ruff format --check backend/app backend/tests backend/migrations scripts
Set-Location backend
& $python -m pip check
& $python -m alembic current
& $python -m alembic check
& $python -m mypy
& $python -m pytest -q tests/test_operations.py --tb=short
& $python -m pytest -q --tb=short --durations=5
```

The sandbox blocked the Windows restricted token for pg_ctl (error 87). The approved native retry reported `Local PostgreSQL ready on 127.0.0.1:5432`. Existing tokenizer, ONNX and GGUF files verified. Ruff reported `All checks passed!` and `114 files already formatted`. Pip reported `No broken requirements found.` Alembic reported `0009_career (head)` and `No new upgrade operations detected.` Mypy reported `Success: no issues found in 61 source files`. The initial suite passed 209 in 297.61 s. After adding the correlation case, the focused run passed 11 in 31.83 s. The full run reported `210 passed in 186.08s (0:03:06)`. Slowest setup was accounts at 8.70 s. Workloads overlapped other checks, so the suite times do not establish an improvement.

```powershell
Set-Location frontend
npm.cmd run lint
npm.cmd run build
.\node_modules\.bin\tsc.cmd --noEmit
```

No ESLint or standalone TypeScript errors. Next.js 16.5.3 compiled and generated 20/20 pages. Rebuilt after placeholder changes. The repository uses Playwright for component interactions. No separate component-test command is defined.

```powershell
Set-Location backend; foreach ($mode in @('--health','','--jobs','--interviews','--career')) { Write-Output "Browser $mode"; & $python -m tests.browser $mode; Write-Output "Exit $LASTEXITCODE" }
```

Health used `npm run test`. The other four modes used `npm run test:accounts`. All exited 0. Health 3/3 in 1.7 min, accounts and library 8/8 in 1.3 min, jobs through exports 5/5 in 2.2 min, interview 1/1 in 2.1 min and tracker with assistant 1/1 in 18.9 s. After the shared style change, `& $python -m tests.browser --career` passed again in 34.8 s with the two added computed-style assertions. No other browser modes were repeated after that CSS-only change. Node warned about color settings. The local model reported its configured 4096-token window below training capacity. The incomplete-JD case exercised the expected clarification state.

```powershell
Set-Location backend
& $python -m tests.release
& $python -m tests.staging
```

Each run reported successful profile, PDF, match, gap, plan, locked preview, 3/5, 4/5, new version, interview, recommendation acceptance, citations and dashboard checks. The first reported `Recovery passed 104794 archive bytes 279.6 seconds`. Its database tool runs use `pg_dump --no-password --format=custom --file <archive>` and `pg_restore --no-password --exit-on-error --single-transaction --no-owner --no-privileges --dbname <disposable> <archive>`. The second reported `Clean migration and repeat passed`, `Runtime privileges passed`, `Staging startup, local models, readiness and session passed` and `server stopped`. The second journey ran with the final API role and event changes. Both ran locally.

```powershell
Set-Location backend; foreach ($name in @('rag_eval','rag_eval --holdout','job_eval','learning_eval','tailor_eval','interview_eval','interview_eval --contrast')) { Write-Output "Run $name"; $parts=$name.Split(' '); & $python -m "tests.$($parts[0])" $parts[1] | Where-Object {$_ -notmatch '^case '}; Write-Output "Exit $LASTEXITCODE" }
```

The loop suppresses synthetic answer lines and preserves metrics. All seven commands exited 0. The final contrast check printed `SQL example and unrelated response, out of 10 [10, 0]`. See [measurements](test-results.md#phase-10-results). From backend, `& $python -m pytest -qs tests/test_career.py::test_measure_reads --tb=short` reported one pass in 15.78 s and the following distributions in milliseconds.

```text
overview 4 [29.4, 29.4, 38.6, 42.8, 56.7]
history 6 [28.4, 29.4, 36.2, 43.2, 45.0]
```

## Deployment checks

Use the [release decision](test-results.md#release-decision) to distinguish local checks from staging acceptance. The local server was started for this run. After checking for active clients and leftover test databases, stop it from the repository root with `backend\.venv\Scripts\python.exe scripts/local_postgres.py stop`.

```powershell
.local/phase10-tools/compose.exe version
$env:POSTGRES_PASSWORD=[guid]::NewGuid().ToString('N')+[guid]::NewGuid().ToString('N'); $env:RUNTIME_PASSWORD=[guid]::NewGuid().ToString('N')+[guid]::NewGuid().ToString('N'); $env:WEB_ORIGIN='https://pilot.example'; $env:MODEL_DIR=(Resolve-Path .local/models).Path; foreach($file in 'infra/docker-compose.yml','infra/compose.staging.yml'){ .local/phase10-tools/compose.exe -f $file config -q; Write-Output "$file $LASTEXITCODE" }
& $python scripts/check_release.py
git diff --check
```

The standalone Compose tool reported v5.8.1 and both configuration checks returned 0. Docker and Podman were absent, and WSL reported it was not installed. No container ran. The scanner printed `239 repository files and 710 generated files scanned` with no flags on both the standalone and restored ordinary build. The scan covers the generated server and static folders. Git warned about LF/CRLF conversion on Windows. The whitespace check exited 0. A local Markdown path and heading check found 335 local links with no unresolved targets. The inventory matched all 51 paths in Git status. The workflow YAML parsed with jobs `verify` and `staging-images`. Remote Actions was not run.

## Standalone rehearsal

The first local `BUILD_STANDALONE=1` build succeeded but PowerShell removed the empty public variable, so Next loaded the development origin from the local environment file. A Node inline build wrapper propagated into its child workers and stopped on a build lock. The following direct CLI invocation preserves an explicitly blank origin without editing developer configuration. The Docker build excludes local environment files. This native probe uses an isolated API, copies static assets into the generated tree and stops both child processes.

```powershell
& $python -c "import subprocess,os;subprocess.run(['node','node_modules/next/dist/bin/next','build'],cwd='frontend',env=dict(os.environ,BUILD_STANDALONE='1',NEXT_PUBLIC_API_BASE_URL=''),check=True)"
Set-Location backend
@'
import os, time, json, sys, shutil, subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from urllib.error import HTTPError, URLError
from tests.database import isolated_database
def wait(url):
    for _ in range(100):
        try:
            with urlopen(url, timeout=3) as r:
                assert json.load(r)["database"] == "connected"
                assert len(r.headers["x-request-id"]) == 32
                return
        except URLError:
            time.sleep(.2)
    raise RuntimeError("Health check failed")
build=Path("../frontend/.next")
assert not any(b"127.0.0.1:8000" in f.read_bytes() for f in (build/"static").rglob("*.js"))
shutil.copytree(build/"static",build/"standalone/.next/static",dirs_exist_ok=True)
api="http://127.0.0.1:8100"
web="http://127.0.0.1:3100"
env={**os.environ,"API_INTERNAL_URL":api,"PORT":"3100","HOSTNAME":"127.0.0.1"}
for name in ("DATABASE_URL","POSTGRES_PASSWORD","SECRET_KEY","RUNTIME_PASSWORD","NEXT_PUBLIC_API_BASE_URL"):
    env.pop(name,None)
with isolated_database(), TemporaryDirectory() as storage:
    p=subprocess.Popen([sys.executable,"-m","uvicorn","app.main:create_app","--factory","--host","127.0.0.1","--port","8100","--no-access-log","--log-level","warning"],env={**os.environ,"APP_ENV":"test","RESUME_STORAGE_DIR":storage})
    try:
        wait(api+"/api/v1/health")
        w=subprocess.Popen(["node","server.js"],cwd=build/"standalone",env=env)
        try:
            wait(web+"/api/v1/health")
            with urlopen(web+"/",timeout=8) as r:
                assert b"127.0.0.1:8000" not in r.read()
            try:
                urlopen(web+"/api/v1/ready",timeout=8)
                raise AssertionError("Readiness exposed")
            except HTTPError as e:
                assert e.code==404
            print("Standalone web, same-origin health, request ID and private readiness passed")
        finally:
            w.terminate()
            w.wait(timeout=15)
    finally:
        p.terminate()
        p.wait(timeout=15)
'@ | & $python -
```

The direct build generated 20/20 pages. The probe reported `Standalone web, same-origin health, request ID and private readiness passed`. Run `npm.cmd run build` again from `frontend` for ordinary local use.

## Empty library measurement

This one-time comparison used the trusted baseline in memory. For reproducing after a commit, substitute `67ca0c2` for HEAD. The test runs a real local query against a fresh empty database and counts calls to the installed adapter. It performs one warm-up per implementation and measures five iterations each.

```powershell
Set-Location backend
@'
import asyncio, subprocess, time
from uuid import uuid4
from app.core.config import Settings
from app.main import create_app
from app.rag.local import MiniLM
from app.rag.providers import Providers
from app.repositories import career_sources
from tests.database import isolated_database
from fastapi.testclient import TestClient
from sqlalchemy import event
from unittest.mock import patch
baseline = {}
exec(subprocess.check_output(["git","show","HEAD:backend/app/repositories/career_sources.py"]), baseline)
embed = MiniLM()
embed.embed_query("warm up")
owner = uuid4()
async def sample(engine, fn):
    async with engine.sessions() as db:
        return await fn(db,engine,owner,"Which Python skills are on my resume?",{"resume"})
with isolated_database(), TestClient(create_app(Settings(app_env="test"),providers=Providers(embed,None))) as c:
    indexer = c.app.state.indexer
    counts = []
    event.listen(c.app.state.sessions.kw["bind"].sync_engine,"before_cursor_execute",lambda *args:counts.append(1))
    for label,fn in (("HEAD",baseline["documents"]),("tree",career_sources.documents)):
        assert not c.portal.call(sample,indexer,fn)
        counts.clear()
        with patch.object(embed,"embed_query",wraps=embed.embed_query) as called:
            times=[]
            for _ in range(5):
                start=time.perf_counter()
                assert not c.portal.call(sample,indexer,fn)
                times.append(round((time.perf_counter()-start)*1000,2))
            print(label,called.call_count,"embeddings",len(counts),"statements", sorted(times),"ms")
'@ | & $python -
```

```text
HEAD 5 embeddings 10 statements [14.47, 15.23, 15.79, 17.73, 20.07] ms
tree 0 embeddings 10 statements [6.05, 6.72, 6.77, 7.29, 7.59] ms
```

## File inventory

The starting tree contained 30 modified and 13 untracked files. No files were staged, committed, pushed or deleted. Ignored builds, caches and test artifacts are outside this source inventory.

**Created during this review**

```text
docs/phase-10-verification.md
```

**Previously clean files modified during this review**

```text
.github/workflows/foundation.yml
backend/app/agents/jobs.py
backend/app/agents/learning.py
backend/app/agents/tailor.py
backend/app/repositories/applications.py
backend/app/repositories/interviews.py
docs/test-results.md
```

**Existing uncommitted files further edited during this review**

```text
README.md
backend/.dockerignore
backend/app/core/operations.py
backend/app/database/deploy.py
backend/app/main.py
backend/app/repositories/career.py
backend/tests/staging.py
backend/tests/test_operations.py
docs/architecture.md
docs/decisions.md
docs/deployment.md
docs/implementation-roadmap.md
docs/requirements-traceability.md
docs/testing-strategy.md
frontend/.dockerignore
frontend/account-tests/career.spec.ts
frontend/app/globals.css
```

**Preserved initial changes without edits during this review** (`M` modified and `??` new relative to HEAD)

```text
M backend/app/api/routes/auth.py
M backend/app/api/routes/health.py
M backend/app/core/config.py
M backend/app/core/identity.py
M backend/app/rag/local.py
M backend/app/repositories/career_sources.py
M backend/app/services/career.py
M backend/app/services/pdf_worker.py
M backend/app/services/resume_files.py
M backend/migrations/env.py
M backend/mypy.ini
M backend/tests/browser.py
M backend/tests/database.py
M frontend/account-tests/accounts.spec.ts
M frontend/app/(student)/layout.tsx
M frontend/app/api/v1/[...path]/route.ts
M frontend/components/status-panel.tsx
M frontend/lib/api.ts
M frontend/lib/server-api.ts
M frontend/next.config.ts
?? backend/Dockerfile
?? backend/tests/release.py
?? frontend/Dockerfile
?? infra/.env.example
?? infra/compose.staging.yml
?? scripts/check_release.py
```
