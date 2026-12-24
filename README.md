# CareerPilot AI

CareerPilot AI now supports student accounts, private profiles and an initial dashboard. Start at [registration](http://127.0.0.1:3000/register) or [sign in](http://127.0.0.1:3000/login). The [public status page](http://127.0.0.1:3000) still checks FastAPI and PostgreSQL on load and manual refresh.

## Upgrading from Phase 1

Keep the existing local environment files. From the repository root run `backend\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt`. Start PostgreSQL and follow [the startup steps](#start-the-application) to apply the account migration and restart both servers. No external identity account, API key or email service is required.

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

### Docker Compose

With the Docker engine and Compose v2 running, use the following command.

```powershell
docker compose --env-file backend/.env -f infra/docker-compose.yml up -d --wait
```

Stop with `docker compose --env-file backend/.env -f infra/docker-compose.yml down`. The named volume persists. Changing the environment password alone does not rotate the password in an existing database.

### Existing PostgreSQL

Skip both local starters. Have a database owner create an empty development database, for example with `createdb -h 127.0.0.1 -U <owner> careerpilot`. Set `DATABASE_URL` to that database using the role authorized to run migrations. Do not use a production database for tests.

## Start the application

In **terminal 1** from the repository root, migrate and start FastAPI.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000 --reload
```

In **terminal 2** from the root, verify the API and start Next.js.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
npm.cmd --prefix frontend run dev
```

Open [system status](http://127.0.0.1:3000), [Swagger UI](http://127.0.0.1:8000/docs), [ReDoc](http://127.0.0.1:8000/redoc) or the [OpenAPI schema](http://127.0.0.1:8000/openapi.json). Stop the foreground servers with Ctrl+C.

`GET /api/v1/health` runs a fresh `SELECT 1`. A live API responds with HTTP 200 and `{"backend":"running","database":"connected"}` or `{"backend":"running","database":"unavailable"}`. Check the database field before treating the stack as ready. A failed, timed-out or malformed response produces an API warning and unknown database status. No database address or driver error is returned. Check the configured URLs, CORS origins and running services before retrying.

## Using a student account

Register with a full name, email and matching password of 12–128 characters. Sign in to open optional [profile setup](http://127.0.0.1:3000/profile). Skip it or enter education and career preferences, then open the [dashboard](http://127.0.0.1:3000/dashboard). Later sign-ins open the dashboard directly. Blank sections contain no invented history. The eight future tools are labeled **Coming soon**.

FastAPI Users manages passwords. A persistent, HttpOnly, Secure, SameSite=Lax cookie identifies a PostgreSQL session. Use the same frontend origin throughout the session. Local Chrome tests used `http://127.0.0.1:3000`. Use HTTPS away from the local loopback context. Sign out revokes the current session. Other tabs in the same browser receive an account-change notification.

The API provides `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET` and `PUT /api/v1/profile/me` and `GET /api/v1/profile/completion`. The browser uses the same-origin Next.js handler for writes. Use the forms for cookie-based testing. See [the API contract](docs/architecture.md#student-accounts-and-profiles) for ownership, CSRF and update rules.

## Environment variables

| File | Variable | Purpose |
| --- | --- | --- |
| `frontend/.env.local` | `NEXT_PUBLIC_API_BASE_URL` | Public API origin, normally `http://127.0.0.1:8000`. Exclude the path. Restart Next.js or rebuild after changes. |
| `frontend/.env.local` | `API_INTERNAL_URL` | Optional server-only FastAPI origin for account requests. Defaults to the public API origin. Use only a trusted backend. |
| `backend/.env` | `APP_ENV` | `development` (default), `test` or `production`. |
| `backend/.env` | `DATABASE_URL` | Required server-only URL in the form `postgresql+psycopg://<user>:<encoded-password>@<host>:<port>/<database>`. Plain `postgresql://` also selects psycopg 3. |
| `backend/.env` | `CORS_ORIGINS` | Required JSON list of permitted HTTP(S) origins. The example allows localhost and 127.0.0.1 on port 3000. |
| `backend/.env` | `POSTGRES_PASSWORD` | Local initialization only. Matches the generated database URL. |
| `backend/.env` | `SESSION_LIFETIME_SECONDS` | Absolute session lifetime, default 86400 seconds. Allowed range 1–2592000. Use the same value across API instances. |
| `backend/.env` | `SECRET_KEY` | Reserved blank placeholder. Database sessions need no JWT signing key. |

## Verification and migrations

Run the following commands from the root with PostgreSQL running. The backend suite intentionally checks the actual configured database.

```powershell
backend\.venv\Scripts\ruff.exe check backend/app backend/tests backend/migrations scripts
Set-Location backend
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m pytest -q
Set-Location ..
```

Revision `0002_student_accounts` follows `0001_foundation` and creates `auth_users`, `auth_sessions` and `student_profiles`. Downgrading removes account data. The test helper checks upgrade, drift, downgrade and re-upgrade on a fresh loopback database. Account tests require a local role with permission to create and drop its own test databases. Keep production credentials out of this workflow.

For the browser suite, keep FastAPI and PostgreSQL running. Playwright starts Next.js if needed. From the root, use installed Chrome on Windows.

```powershell
Set-Location frontend
$env:BROWSER_CHANNEL = "chrome"
npm.cmd test
npm.cmd run lint
npm.cmd run build
```

Alternatively, leave `BROWSER_CHANNEL` unset and run `npx playwright install chromium` once in `frontend`. The tests check the real response, interrupt a request to exercise the error state, retry against FastAPI and check a mobile viewport. Screenshots go under `frontend/test-results`. To serve a production build locally, stop the dev server and run `npm.cmd start` from `frontend`.

After the build, run the account browser suite in the same PowerShell session from `frontend` with ports 3100 and 8100 free.

```powershell
Set-Location ../backend
.\.venv\Scripts\python.exe -m tests.browser
```

The runner starts an isolated test API and a Next.js production server with a 12-second test session lifetime. It creates a temporary database and removes it at the end. Use this runner for account tests. The separate `npm.cmd test` command covers the Phase 1 health UI.

## Scope and verification limits

Local testing covered Windows, native PostgreSQL, FastAPI Users and Chrome. Docker Compose and remote GitHub Actions remain untested. Email ownership verification and password recovery delivery are unconfigured, so there is no recovery link. A public deployment still needs HTTPS, a least-privilege database role, abuse controls and operational policies such as expired-session cleanup. Use synthetic data for local testing, particularly on synced drives. No resume or AI workflows are active.

See [architecture](docs/architecture.md), [decisions](docs/decisions.md), [traceability and results](docs/requirements-traceability.md) and [implementation order](docs/implementation-roadmap.md).
