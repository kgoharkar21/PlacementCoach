# CareerPilot AI

CareerPilot AI supports student accounts, private profiles, a PDF resume library, retrieval for confirmed versions, job matching, learning roadmaps, [AI Resume Tailor](#ai-resume-tailor) and [Interview Coach](#interview-coach), [Application Tracker and AI Career Assistant](#applications-and-career-assistant). Start at [registration](http://127.0.0.1:3000/register) or [sign in](http://127.0.0.1:3000/login). The [public status page](http://127.0.0.1:3000) checks FastAPI and PostgreSQL on load and manual refresh.

**Phase 10 passed local integration. Private staging is pending.** The schema still ends at `0009_career`. See [measured results and open release gates](docs/test-results.md#phase-10-results) and the [private deployment guide](docs/deployment.md). Use only synthetic records on this development setup.

## Upgrading from Phases 1–8

Keep the existing local environment files. From the repository root run `backend\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt` for dependencies including ReportLab and python-docx. Start PostgreSQL, install the [vector extension](#start-postgresql) and follow [the startup steps](#start-the-application) to apply pending migrations through `0009_career` and restart both servers. No external identity account, API key or email service is required.

## First-time setup

Use PowerShell at the repository root. The verified Windows environment used Node.js 24, npm 11, Python 3.12, PostgreSQL 17 and Chrome. Use one database option below. Reserve loopback ports 3000, 8000 and 5432.

```powershell
python -m venv backend/.venv
backend\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
backend\.venv\Scripts\python.exe scripts/setup_env.py
npm.cmd ci --prefix frontend
```

If Python is installed through the Windows launcher, substitute `py -3.12` for `python`. On the original workstation the virtual environment is already installed. The interpreter used to create it was `& "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"`. On macOS or Linux use `python3.12`, `backend/.venv/bin/python` and `npm` with forward slashes.

The setup script creates `backend/.env` and `frontend/.env.local` from the checked-in examples. It generates one random local database password and preserves existing files. Missing or invalid backend settings prevent startup. Do not commit local environment files. Git ignores do not control cloud synchronization. Keep credentials and live database files outside synced folders for ongoing development.

## Start PostgreSQL

Choose **one** option. Both create a local development role and database named `careerpilot` on initial startup. These development credentials are unsuitable for deployment.

### Windows x64 without Docker

The following npm command is a one-time installation of PostgreSQL binaries under the ignored `.local` directory. It is already done in this workspace.

```powershell
npm.cmd install --prefix .local --no-fund --no-audit --ignore-scripts @embedded-postgres/windows-x64@17.12.0-beta.19
backend\.venv\Scripts\python.exe scripts/local_postgres.py start
```

The helper initializes `.local/pgdata` with password authentication and binds to 127.0.0.1. Run it under the same Windows account each time. To stop the database while preserving data, run `backend\.venv\Scripts\python.exe scripts/local_postgres.py stop`.

The embedded Windows distribution does not contain pgvector. Install the extension once after initializing PostgreSQL. This workspace already has it. This development recipe uses the [community Windows build](https://github.com/andreiramani/pgvector_pgsql_windows) of pgvector 1.0.0 for PG17 x64. The installer verifies the pinned SHA-256 and installs only the DLL, control and creation SQL in the project-local distribution. For another server use [upstream build instructions](https://github.com/pgvector/pgvector#installation) or a managed pgvector-enabled database.

```powershell
Invoke-WebRequest -UseBasicParsing "https://raw.githubusercontent.com/andreiramani/pgvector_pgsql_windows/main/zip/1.0.0/vector.v1.0.0-pg17.zip" -OutFile .local/vector.v1.0.0-pg17.zip
backend\.venv\Scripts\python.exe scripts/install_pgvector.py
```

The migration executes `CREATE EXTENSION IF NOT EXISTS vector`. A missing control file means the extension package is missing on the server. Have the database administrator install or enable it if the migration role lacks permission. Ensure disposable test databases can create the extension too.

### Docker Compose

With the Docker engine and Compose v2 running, use the following command. Compose now uses `pgvector/pgvector:pg17` with the existing PG17 data volume. Back up existing data before changing images.

```powershell
docker compose --env-file backend/.env -f infra/docker-compose.yml up -d --wait
```

Stop with `docker compose --env-file backend/.env -f infra/docker-compose.yml down`. The named volume persists. Changing the environment password alone does not rotate the password in an existing database.

### Existing PostgreSQL

Skip both local starters. Have a database owner create an empty development database, for example with `createdb -h 127.0.0.1 -U <owner> careerpilot`. Set `DATABASE_URL` to that database using the role authorized to run migrations. Do not use a production database for tests.

## Local retrieval models

The core application and ordinary tests only need the backend requirements and pgvector. The optional CPU packages and weights below enable live retrieval and grounded answers. The approved models are installed in this checkout. Use Python 3.12 on Windows x64. Run from the repository root for a new install.

```powershell
backend\.venv\Scripts\python.exe -m pip install --only-binary=:all: --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu -r backend/requirements-local.txt
backend\.venv\Scripts\python.exe scripts/download_models.py
```

Set `RAG_EMBEDDING_PROVIDER=local` and `RAG_LLM_PROVIDER=local` in `backend/.env` and restart the API. Both default to `disabled` in the example. Downloads are pinned and verified in ignored `.local/models`. Inference uses local files. No provider key is needed. A missing model or invalid provider response produces a safe failure. No synthetic model serves application traffic.

## Start the application

In **terminal 1** from the repository root, migrate and start FastAPI.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log --reload
```

In **terminal 2** from the root, verify the API and start Next.js.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
npm.cmd --prefix frontend run dev
```

Open [system status](http://127.0.0.1:3000), [Swagger UI](http://127.0.0.1:8000/docs), [ReDoc](http://127.0.0.1:8000/redoc) or the [OpenAPI schema](http://127.0.0.1:8000/openapi.json). Stop the foreground servers with Ctrl+C.

`GET /api/v1/health` runs a fresh `SELECT 1`. A live API responds with HTTP 200 and `{"backend":"running","database":"connected"}` or `{"backend":"running","database":"unavailable"}`. Check the database field before treating the stack as ready. A failed, timed-out or malformed response produces an API warning and unknown database status. No database address or driver error is returned. Check the configured URLs, CORS origins and running services before retrying.

## Using a student account

Register with a full name, email and matching password of 12–128 characters. Sign in to open optional [profile setup](http://127.0.0.1:3000/profile). Skip it or enter education and career preferences, then open the [dashboard](http://127.0.0.1:3000/dashboard). Later sign-ins open the dashboard directly. Blank sections contain no invented history. Open **Resume Library** to manage source documents. Use **Application Tracker** to manage applications or **AI Career Assistant** to review your own records.

FastAPI Users manages passwords. A persistent, HttpOnly, Secure, SameSite=Lax cookie identifies a PostgreSQL session. Use the same frontend origin throughout the session. Local Chrome tests used `http://127.0.0.1:3000`. Use HTTPS away from the local loopback context. Sign out revokes the current session. Other tabs in the same browser receive an account-change notification.

The API provides `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET` and `PUT /api/v1/profile/me` and `GET /api/v1/profile/completion`. The browser uses the same-origin Next.js handler for writes. Use the forms for cookie-based testing. See [the API contract](docs/architecture.md#student-accounts-and-profiles) for ownership, CSRF and update rules.

## Managing resumes

Open the [library](http://127.0.0.1:3000/resumes) after signing in. Upload a PDF with selectable text. Each library upload creates a new resume, including identical filenames. **New version** keeps the old upload. Open a filename to compare the original PDF and page text with automatic suggestions. Enter list items on separate lines. Review the evidence and save a draft or explicitly confirm verified details. A later draft clears confirmation. A scan or very short document stays in review. Replace it with a readable export. Retry a failed field extraction from the review screen.

**Delete resume** moves the entire record to private trash. Restore it from **Trash**. Delete or restore individual versions from **Version history**. Remove the final version by moving the parent to trash. No automatic purge is scheduled. Stored PDFs and database records continue to occupy space.

Use synthetic documents in development. Before using any personal documents, set a non-synced, access-controlled storage directory and secure the PostgreSQL data directory and backups. This checkout may be inside OneDrive. Changing the storage directory does not migrate existing files. See [the resume API and schema](docs/architecture.md#private-resume-library).

## Verify retrieval

Confirm a text-readable resume in the library. The API registers the version and schedules indexing after the review transaction commits. Search uses original page text only. Run the following commands from the root in a new PowerShell window. The first three commands use disposable PostgreSQL databases and synthetic PDFs. The last command is an optional trusted operator backfill for one existing owner. Replace the UUID placeholder before running it.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pytest -q tests/test_rag.py
.\.venv\Scripts\python.exe -m tests.rag_eval
.\.venv\Scripts\python.exe -m tests.rag_eval --holdout
.\.venv\Scripts\python.exe -m app.rag.backfill --owner <student-uuid>
```

Use `--reindex` after an intentional embedding space or chunk configuration change. Existing compatible versions are skipped. See the [authenticated API](docs/architecture.md#shared-retrieval) and [evaluation results](docs/test-results.md#phase-4-results). For persistent chat, open [AI Career Assistant](http://127.0.0.1:3000/career-assistant). API testing from the signed-in frontend origin can use the existing session through the browser console on the same loopback host.

```javascript
const rag = async (path, body = {}) => {
  const r = await fetch("http://127.0.0.1:8000/api/v1/rag/" + path, {
    method: "POST", credentials: "include",
    headers: { "X-CareerPilot": "1", "Content-Type": "application/json" },
    body: JSON.stringify(body)
  })
  return r.json()
}
await rag("documents/backfill")
await rag("search", { query: "Which technical skills are listed?", top_k: 2 })
await rag("query", { query: "Which technical skills are listed?" })
```

## Job Matcher

Install the [local providers](#local-retrieval-models) and enable both switches for analysis. The normal backend dependencies include LangGraph. Apply migrations through `0009_career` as in [startup](#start-the-application). Open [Job Matcher](http://127.0.0.1:3000/jobs) after signing in. Confirm a readable version in the Resume Library and allow indexing to finish. For a legacy version, use [backfill](#verify-retrieval).

Paste a posting or import a text PDF and review the extracted text. The PDF is temporary. Optional URLs stay inert. Save up to 12,000 characters. For reliable extraction use short lines, for example

```text
Required skills: Python, PostgreSQL
Preferred skills: Rust
Responsibilities: Write tests
```

Choose a resume and exact version. Confirm the displayed profile facts only if accurate. Select **Save and analyze**. Check the original text and evidence under each result. If review is needed, edit the description and run again. Correct omissions in the resume and reconfirm it before rerunning. Use **I don’t meet this requirement** only for a genuine gap. This saves a new report. History retains prior snapshots. Job trash is restorable.

Run these from the root after the production build, with local PostgreSQL running and ports 3100 and 8100 free. The last two commands use installed local weights.

```powershell
Set-Location backend
$env:BROWSER_CHANNEL = "chrome"
.\.venv\Scripts\python.exe -m pytest -q tests/test_jobs.py
.\.venv\Scripts\python.exe -m tests.job_eval
.\.venv\Scripts\python.exe -m tests.browser --jobs
```

See [job API and limits](docs/architecture.md#job-matcher) and [measurements](docs/test-results.md#phase-5-results). No external job feed, scraping or hiring score is involved.

## Learning roadmap

Use the [existing local models](#local-retrieval-models) and [startup commands](#start-the-application). No additional downloads are needed on this workstation. After a successful [job match](#job-matcher), choose **Review skill gaps** or open [Skill Gap Analyzer](http://127.0.0.1:3000/learning). Choose the exact report and check its source version. You can skip any clarification. Selecting **No, I need to learn it** adds a self-reported gap without changing that match. A partial match suggests practice only for its unsupported parts.

Enter hours per study day, select weekdays and set a target date. Check priorities, optionally approve private text notes for indexing, then generate a draft. Without a suitable note, the task suggests a resource type to look for. These are practice estimates. Review the activities and adjust effort, dates and order before **Accept and save plan**. To add your own exercise, use **Add related task**. Track or reopen work from [Saved plans](http://127.0.0.1:3000/learning?tab=plans). Regeneration requires confirmation. Only approving the replacement archives previous versions for that report. If answers change after generation, generate a fresh draft. Restore a trashed job or resume to see its plans again.

For isolated verification use [the standard commands](#verification-and-migrations) and [live Chrome suite](#job-matcher). The following PowerShell commands from the repository root check the new API and run a synthetic live planner evaluation. Keep PostgreSQL running.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pytest -q tests/test_learning.py
.\.venv\Scripts\python.exe -m tests.learning_eval
```

See [planning rules and endpoints](docs/architecture.md#learning-roadmap) and [Phase 6 results](docs/test-results.md#phase-6-results).

## AI Resume Tailor

Enable both [local models](#local-retrieval-models). Use a private, writable, non-synced `RESUME_STORAGE_DIR` outside the web root. Confirm an uploaded resume, let indexing finish and [analyze a job](#job-matcher) with that exact version. Include profile facts in the match only if reviewed. Open **Tailor this resume** from the report or select the original and saved match in [AI Resume Tailor](http://127.0.0.1:3000/resume-tailor).

Choose **Generate tailored resume** and follow the run. Check job alignment, supporting evidence and the preview. If there is too little evidence for five questions, review the original and rerun matching. Factual corrections require a new match. Section edits and regeneration create a separate locked version. The prior preview and attempts remain accessible while the job and original are visible.

Take the five-question quiz and review the explanations. Scores of 0–3 leave a locked version locked. A 4 or 5 unlocks PDF and DOCX for this version only. Retakes are unlimited, with a temporary limit of 30 new submissions per minute per version. A later failure leaves an earlier pass intact. Both exports are created privately before preview. If storage is unavailable, retry after recovery. A permanently lost file requires restoring the original object from backup or generating and passing a new version.

For the live timing and SQL check, run `.\.venv\Scripts\python.exe -m tests.tailor_eval` from `backend` using the installed models. The [live browser command](#job-matcher) includes tailoring. See the [contract](docs/architecture.md#resume-tailor) and [local results](docs/test-results.md#phase-7-results).

## Interview Coach

Apply `0008_interviews`, enable both [local models](#local-retrieval-models) and restart the API and web server. Open [Interview Coach](http://127.0.0.1:3000/interviews) on the dashboard. Choose a role and optionally confirm profile skills or select a saved analyzed match. The match fixes both the JD and the reviewed original version. Use Job Matcher first if a JD has no completed analysis.

Choose technical, HR, project or mixed practice, the difficulty and 5–10 questions. Optional topics are comma-separated. Submit one text response at a time. Return from history to resume saved work. Evaluation can take several minutes on CPU. Retry a failed run from the session. When source details have changed, review them and select a fresh report.

Review feedback and verify AI suggestions independently. Compare similar sessions, approve a suggested task or dismiss it. Find approved exercises under Learning → Interview practice. They leave your scheduled roadmap intact. See the [contract](docs/architecture.md#interview-coach) and [results](docs/test-results.md#phase-8-results).

After building the frontend, run the following from `backend` with local PostgreSQL and model files available. Set `$env:BROWSER_CHANNEL='chrome'` to use installed Chrome.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_interviews.py
.\.venv\Scripts\python.exe -m tests.interview_eval --contrast
.\.venv\Scripts\python.exe -m tests.interview_eval
.\.venv\Scripts\python.exe -m tests.browser --interviews
```

## Environment variables

| File | Variable | Purpose |
| --- | --- | --- |
| `frontend/.env.local` | `NEXT_PUBLIC_API_BASE_URL` | Public API origin, normally `http://127.0.0.1:8000`. Exclude the path. Restart Next.js or rebuild after changes. |
| `frontend/.env.local` | `API_INTERNAL_URL` | Trusted server-only FastAPI origin. Required when the public API origin is absent. Staging health then uses the same-origin proxy. |
| `backend/.env` | `APP_ENV` | `development` (default), `test`, `staging` or `production`. The latter two require the deployment settings below. |
| `backend/.env` | `DATABASE_URL` | Required server-only URL in the form `postgresql+psycopg://<user>:<encoded-password>@<host>:<port>/<database>`. Plain `postgresql://` also selects psycopg 3. |
| `backend/.env` | `CORS_ORIGINS` | Required JSON list of permitted HTTP(S) origins. The example allows localhost and 127.0.0.1 on port 3000. |
| `backend/.env` | `POSTGRES_PASSWORD` | Local initialization only. Matches the generated database URL. |
| `backend/.env` | `SESSION_LIFETIME_SECONDS` | Absolute session lifetime, default 86400 seconds. Allowed range 1–2592000. Use the same value across API instances. |
| `backend/.env` | `RESUME_STORAGE_DIR` | Absolute private path outside the frontend. Blank defaults to ignored `.local/resumes` under the repository. |
| `backend/.env` | `RESUME_MAX_BYTES` | PDF bytes, default 5242880 (5 MiB), range 1024–26214400. Multipart overhead allowance is 8192 bytes. |
| `backend/.env` | `RESUME_MAX_PAGES` | 20 pages by default, range 1–100. |
| `backend/.env` | `RESUME_MAX_CHARS` | 120000 extracted characters per document, range 100–500000. |
| `backend/.env` | `RESUME_TIMEOUT_SECONDS` | PDF subprocess deadline, default 10 seconds, range 1–60. |
| `backend/.env` | `RAG_EMBEDDING_PROVIDER`, `RAG_LLM_PROVIDER` | Independently choose `disabled` or `local`. Local answers use Qwen2.5 1.5B Instruct Q4_K_M. |
| `backend/.env` | `RAG_EMBEDDING_MODEL`, `RAG_DIMENSIONS` | Local `all-MiniLM-L6-v2` requires 384 dimensions. |
| `backend/.env` | `RAG_CHUNK_CHARS`, `RAG_OVERLAP` | Defaults 600 and 80 characters. Overlap must stay below half the maximum. MiniLM also caps each span at 254 content tokens. |
| `backend/.env` | `RAG_METRIC`, `RAG_TOP_K`, `RAG_THRESHOLD` | Exact `cosine` (default) or `l2`, 5 results by default (1–20), score floor 0.38 (0–1). Recalibrate for other metrics or models. |
| `backend/.env` | `RAG_CONTEXT_TOKENS` | Default 3000 for evidence with conservative UTF-8 accounting. The local model also checks the final prompt against its 4096-token window. |
| `backend/.env` | `SECRET_KEY` | Reserved blank placeholder. Database sessions need no JWT signing key. |
| Private Compose env | `POSTGRES_PASSWORD`, `RUNTIME_PASSWORD` | Two independent 64-character lowercase hex secrets. Compose builds separate owner and runtime database URLs. Only the migration process receives the raw runtime variable. |
| Private Compose env | `WEB_ORIGIN`, `MODEL_DIR` | Exact private HTTPS web origin and absolute host directory for the three verified local weights. See [blank example](infra/.env.example). |
| Docker web build | `BUILD_STANDALONE` | Set to 1 by the Dockerfile. Omit the public API origin and use the server-only URL at runtime. |

## Applications and Career Assistant

Follow [startup](#start-the-application) including Alembic. No new packages, keys or external services are required. Use the existing [local models](#local-retrieval-models) for chat. The tracker and Application Agent work without inference.

1. Open [Application Tracker](http://127.0.0.1:3000/applications). Add a company and role, optional dates, rounds, notes, saved job and ready tailored version. Update the stage, add a milestone and review the timeline. Deadlines cover active records from today through seven days ahead in UTC.
2. Choose **Review application**. Check the recorded facts and the suggested action. **Accept suggestion** replaces the next action and clears its date. No email, submission, external lookup or calendar entry occurs.
3. Open [AI Career Assistant](http://127.0.0.1:3000/career-assistant). Start a conversation, ask about your confirmed resume or application progress and expand the sources. Personal answers extract saved evidence. Guidance is fallible. If evidence is missing or inconsistent, check and update the source before asking again.
4. Reopen a conversation to continue or retry a failed reply. Confirm permanent deletion of an application or conversation only when ready. Separate chat history can retain earlier summaries. See [scope and retention](docs/architecture.md#applications-and-career-assistant).

For Phase 9 checks after building the frontend, use the following from the repository root with PostgreSQL running.

```powershell
Set-Location backend
$env:BROWSER_CHANNEL = "chrome"
.\.venv\Scripts\python.exe -m pytest -qs tests/test_career.py
.\.venv\Scripts\python.exe -m tests.browser --career
```

## Verification and migrations

Run the following commands from the root with PostgreSQL running. The backend suite intentionally checks the actual configured database.

```powershell
backend\.venv\Scripts\ruff.exe check backend/app backend/tests backend/migrations scripts
backend\.venv\Scripts\ruff.exe format --check backend/app backend/tests backend/migrations scripts
Set-Location backend
.\.venv\Scripts\python.exe -m mypy
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m pytest -q
Set-Location ..
```

Revision `0002_student_accounts` follows `0001_foundation` and creates `auth_users`, `auth_sessions` and `student_profiles`. Revision `0003_resume_library` adds `resumes` and `resume_versions`. Revision `0004_rag_documents` enables pgvector and adds `documents` and `document_chunks`. Revision `0005_jobs` adds `job_descriptions`, `job_matches` and exact-version ownership constraints. Revision `0006_learning` adds same-owner learning records and a distinct private study source. Its downgrade requires resolving retained study notes first. Revision `0007_tailor` adds immutable tailored versions, quizzes, attempts and grants. Revision `0008_interviews` adds text interview sessions, answers and optional practice tasks. Revision `0009_career` adds `applications`, `application_events`, `conversations`, `agent_runs` and `messages`. Downgrades discard the corresponding database records and do not manage private files. Back up both stores together. The test helper checks upgrade, drift, downgrade and re-upgrade on a fresh loopback database. Account tests require a local role with permission to create and drop its own test databases. Keep production credentials out of this workflow.

For the browser suite, keep FastAPI and PostgreSQL running. Playwright starts Next.js if needed. From the root, use installed Chrome on Windows.

```powershell
Set-Location frontend
$env:BROWSER_CHANNEL = "chrome"
npm.cmd test
npm.cmd run lint
npm.cmd run build
.\node_modules\.bin\tsc.cmd --noEmit
```

Alternatively, leave `BROWSER_CHANNEL` unset and run `npx playwright install chromium` once in `frontend`. The tests check the real response, interrupt a request to exercise the error state, retry against FastAPI and check a mobile viewport. Screenshots go under `frontend/test-results`. To serve a production build locally, stop the dev server and run `npm.cmd start` from `frontend`.

After the build, run the account and resume browser suite in the same PowerShell session from `frontend` with ports 3100 and 8100 free.

```powershell
Set-Location ../backend
.\.venv\Scripts\python.exe -m tests.browser
```

The runner starts an isolated test API and a Next.js production server with a 25-second test session lifetime. It creates a temporary database, a synthetic PDF and separate temporary storage and removes them at the end. Use this runner for account and resume tests. The separate `npm.cmd test` command covers the Phase 1 health UI.

## Phase 10 verification

Use synthetic data. See [Phase 10 results](docs/test-results.md#phase-10-results) for what actually ran. Follow [the private staging runbook](docs/deployment.md) for image builds, environment variables, migration roles, HTTPS, health, monitoring, backups and rollback. Keep public deployment disabled until the release gates pass.

Run [the normal regression checks](#verification-and-migrations) first. With PostgreSQL running, a production web build, the approved [local adapters](#local-retrieval-models) installed and verified PostgreSQL 17 tools on PATH, use these additional commands in PowerShell from the repository root. The release exercise requires `pg_dump` and `pg_restore`. The separate role rehearsal requires `initdb` and `pg_ctl` from a pgvector-enabled local installation and an OS account allowed to run PostgreSQL. Both use disposable databases. Never point tests at deployed infrastructure.

```powershell
backend\.venv\Scripts\python.exe scripts/check_release.py
Set-Location backend
$env:BROWSER_CHANNEL = "chrome"
.\.venv\Scripts\python.exe -m tests.browser --health
.\.venv\Scripts\python.exe -m tests.browser
.\.venv\Scripts\python.exe -m tests.browser --jobs
.\.venv\Scripts\python.exe -m tests.browser --interviews
.\.venv\Scripts\python.exe -m tests.browser --career
.\.venv\Scripts\python.exe -m tests.release
.\.venv\Scripts\python.exe -m tests.staging
```

The `--health` mode runs `npm test` with its own FastAPI process. Free ports 3000 and 8000 first. Run one browser suite at a time. The staging rehearsal creates its own cluster and runs the full synthetic student journey with the restricted role. It never contacts a hosted service. CI now includes the release scan, type checks and a separate staging image build. A green build alone cannot verify runtime mounts, HTTPS or restore.

The public health page reports API and database status. For direct operator checks use `GET /api/v1/ready` on the private API. Provision the private storage directory first. A missing or unwritable directory, wrong schema, absent vector extension or unavailable configured weights returns 503. Disabled local providers are allowed only outside staging and production. See [operational limits](docs/architecture.md#phase-10-operations).

## Scope and verification limits

Local testing covered Windows, native PostgreSQL, FastAPI Users and Chrome. Local Compose syntax validation is separate from running containers. Remote GitHub Actions remains unverified. Email ownership verification and password recovery delivery are unconfigured, so there is no recovery link. A public deployment still needs HTTPS, a least-privilege database role, abuse controls and operational policies such as expired-session cleanup. Use synthetic data for local testing, particularly on synced drives. Parsing uses local heuristics. Review all suggestions. Retrieval and extractive answers use approved local models for confirmed originals. OCR, voice and video interviews remain unimplemented.

See [architecture](docs/architecture.md), [decisions](docs/decisions.md), [traceability and results](docs/requirements-traceability.md) and [implementation order](docs/implementation-roadmap.md).
