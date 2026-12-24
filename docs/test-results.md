# CareerPilot AI test results

## Phase 1 results

**24 December 2026 · Windows x64 · local development.** The final Phase 1 execution passed **12/12 backend tests and 3/3 browser tests**. This record summarizes the original run. The final documentation review did not rerun the application, tests or build.

The run used Python 3.12, Node.js 24, Next.js 16.5.3, FastAPI, Chrome and a portable PostgreSQL 17.12 cluster on loopback. See [reproduction commands](../README.md#verification-and-migrations), [testing strategy](testing-strategy.md) and [F01 traceability](requirements-traceability.md#phase-1-verification).

| Check | Outcome | Evidence from the Phase 1 run |
| --- | --- | --- |
| Local setup and startup | Verified | Setup preserved existing environment files on a second run. Git ignored local settings, the virtual environment and cluster. Uvicorn and Next.js started. The dashboard and API documentation responded. |
| [Backend suite](../backend/tests/test_foundation.py) · `python -m pytest -q` | 12/12 passed | Seven invalid configuration cases and five tests covering startup with a real query, an unavailable database, API contract and origins, response validation and sanitized errors. |
| [Browser suite](../frontend/tests/health.spec.ts) · `npm test` | 3/3 passed | Chrome displayed the live response, handled a deliberately interrupted request and retried successfully. The mobile test checked width and refresh visibility. Desktop and mobile screenshots were inspected. |
| PostgreSQL connectivity and outage recovery | Verified | The live API returned `running` and `connected`. With the local cluster stopped, Chrome showed FastAPI running and the database unavailable. After restart the API returned `connected` again. |
| Alembic migrations | Passed | `alembic upgrade head`, `alembic current` and `alembic check` confirmed revision `0001_foundation` with no detected schema drift. Inspection found only `alembic_version`. |
| Frontend production build | Passed | `npm run build` completed compilation, TypeScript checking and static generation. Browser tests targeted the development server. |
| ESLint and Ruff | Passed | `npm run lint`, `ruff check` and `ruff format --check` passed. The ESLint 9 support warning remains documented in [D13](decisions.md). |
| Python dependency check | Passed | `python -m pip check` found no broken requirements. |
| Docker Compose | Untested | Docker was unavailable. The Windows cluster supplied the database for local verification. |
| Remote GitHub Actions | Untested | Workflow configuration exists. No hosted run was verified. |

The two automated suites account for 15 tests. The live database restart, migration checks, lint, build and visual inspection are separate observations. Product acceptance tests, quiz cases, production deployment and later phases remain unverified.

### Issues resolved during Phase 1

The first page load exposed a missing font stylesheet. The initial outage assertion also matched the Next.js route announcer. The import was corrected and the assertion scoped to the main content. Screenshot review caught an illustration overlapping the mobile status text. The layout was adjusted and reviewed again. Ruff findings were fixed before the final run.

## Performance and optimization review

The following timings came from the **final local tool output**. They describe individual executions on this workstation. No controlled performance comparison was run.

| Operation | Reported duration | Scope |
| --- | --- | --- |
| pytest | 3.57 s | Entire backend test suite |
| Playwright | 4.1 s | Three browser tests with one worker |
| Next.js compilation | 957 ms | Compilation stage only |
| Next.js TypeScript check | 3.2 s | Type-checking stage only |
| Next.js static generation | 240 ms | Static generation stage only |

### Implementation observations

- [Database connections](../backend/app/database/connection.py) use a shared engine, bounded pooling, checkout validation and timeouts. Each health request executes `SELECT 1` and releases its connection. The outage drill verified recovery behavior. Pool capacity and query latency remain unmeasured.
- The [status panel](../frontend/components/status-panel.tsx) checks on mount and manual refresh, disables refresh while pending and aborts requests on cleanup or timeout. The [API client](../frontend/lib/api.ts) bypasses caching to keep health results current. There is no periodic polling loop.
- The build generated a static landing page. Live health data is fetched in the browser. The build output provides no evidence of browser rendering speed or production capacity.

**Unmeasured areas** include end-to-end request latency, recovery time, throughput under concurrency, CPU and memory use, bundle transfer size and Core Web Vitals. No speedup or benchmark target is claimed. If performance becomes a concern, measure the affected path under a repeatable workload before changing pooling, caching or rendering behavior.
