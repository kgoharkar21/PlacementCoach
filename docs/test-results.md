# CareerPilot AI test results

## Phase 3 results

**24–25 December 2026 · Windows x64 · Python 3.12.14 · PostgreSQL 17.12 · Node 24 · Chrome.** The pre-change regression run passed 26 backend tests in 10.08 s, three health browser tests in 7.1 s and five account browser tests in 26.8 s. The final run passed **34/34 backend tests and 11/11 browser tests**, including those earlier cases. The suites changed between runs. Their times are observations of different workloads.

| Local check | Result | Evidence |
| --- | --- | --- |
| Backend · `python -m pytest -q --durations=6 -x --tb=short` | 34 passed in 16.00 s | 12 foundation, 14 account and [eight resume tests](../backend/tests/test_resumes.py) with temporary storage and real migrated PostgreSQL. |
| Health · `npm.cmd test` | 3 passed in 3.5 s | Live health, simulated browser network interruption and retry, mobile layout. The separate physical PostgreSQL outage and recovery record is from Phase 1. |
| Production frontend · `python -m tests.browser` | 8 passed in 45.6 s | Five account journeys and three [resume journeys](../frontend/account-tests/accounts.spec.ts). Expiry took 26.3 s with a 25-second test session. The complete upload, edit, confirm, replace, trash and recover journey took 7.7 s. |
| Migrations and development services | Passed | `alembic upgrade head`, `alembic current` and `alembic check` confirmed `0003_resume_library` without drift. The disposable databases passed downgrade to 0001 and re-upgrade. Six tables including migration tracking were present in development. No temporary test databases remained. The restarted API reported a connected database and denied anonymous library reads. |
| Code quality | Passed | Ruff lint and format checks on 38 Python files, pip check, ESLint, `tsc --noEmit` and `npm.cmd run build`. The successful build reported 2.4 s to compile and 4.2 s for TypeScript. |
| Review | Passed locally | Inspected the protected original PDF with visible fixture text in desktop and 375 px Chrome captures. Reviewed the exposed routes and checked the [file inventory](requirements-traceability.md#phase-3-files). |
| Docker Compose and remote GitHub Actions | Untested | No container or hosted execution verified. |

**Security and consistency.** Anonymous uploads and previews were denied. A second account could not discover, read, replace, modify, preview, trash, restore or retry the first account’s source. Tests rejected injected form fields, bad origins, unsafe names, MIME mismatch, invalid signatures, malformed and encrypted files, named script actions, excessive size, pages and text. Captured error responses and test logs were checked for synthetic markers. A simulated worker timeout and database commit failure left no partial file or source. Concurrent replacements produced versions 2 and 3. Trash preserved files, hid previews and restored the previous corrections. AC-02 passed with synthetic evidence.

**Performance review.** SQLAlchemy instrumentation counted two resume-table statements for one source and two for three sources with five total versions. Counts exclude identity queries. Neither listing selected page text or parsed fields. The upload form reads its limits separately without querying the library. Uploads use spooled multipart files and 64 KiB private storage writes. Previews stream 64 KiB chunks. A dedicated subprocess bounds PDF work, with at most two concurrent uploads per API process. The editor reads form values at save time. The review response still includes original evidence, and history loads all version metadata for one source. Query counts do not establish latency or throughput. No production load, memory, cold-start, large-history or extraction accuracy benchmark was collected.

**Issues resolved and limits.** Early checks caught a deprecated synthetic action helper, ambiguous browser selectors, an upload hydration race and insufficient test session duration. The browser suite now waits for file selection to become interactive and still tests actual expiry. A direct PDF stream in the synthetic fixture parsed but rendered blank in Chrome. Writing an indirect page stream fixed the preview. A Windows generated-file permission error cleared on rebuild. No production session setting changed.

The parser is a deterministic baseline. Unusual layouts can miss or misclassify fields. Blank pages exercise insufficient text. Image-heavy real documents, other browsers, malicious document containment, malware scanning, hard process memory limits, cloud storage, machine crashes during commit, permanent erasure and disaster recovery were not validated. No private student resumes were used. OCR, external AI and RAG remain unimplemented.

## Phase 2 results

**24 December 2026 · Windows x64 · local PostgreSQL 17.12 · Chrome.** Before edits, the 12 foundation backend tests, three browser tests, lint, migrations and production build passed. Final combined results were **26/26 backend tests and 8/8 browser tests**. The original 15 tests are included in those totals.

| Check | Final result | Evidence |
| --- | --- | --- |
| Backend · `python -m pytest -q` | 26/26 passed in 9.94 s | 12 foundation cases and 14 [account cases](../backend/tests/test_accounts.py) using FastAPI Users 15.0.5 with real PostgreSQL. |
| Health browser · `npm test` | 3/3 passed in 4.7 s | Existing Next.js development service, FastAPI startup, live database, interrupted request, retry and mobile layout. |
| Account browser · `python -m tests.browser` | 5/5 passed in 26.4 s | [Production-build journeys](../frontend/account-tests/accounts.spec.ts) cover forms, password controls, pending and rejected login, optional setup, mobile navigation, persistence, edits, completion, eight upcoming modules, two-tab sign-out, returning login and actual session expiry. |
| Migrations | Passed | Alembic applied `0002_student_accounts` to development with no detected drift. The disposable database also passed downgrade to the foundation and re-upgrade. |
| Quality | Passed | Ruff lint and formatting, `pip check`, ESLint, standalone `tsc --noEmit` and the Next.js production build with TypeScript checks. |
| Final inspection | Passed | The development database held Alembic tracking and the three Phase 2 tables. No temporary account test databases remained. Both private routes redirected anonymous requests to login. All 77 internal documentation links resolved. |
| Docker Compose and remote GitHub Actions | Untested | Workflow configuration includes the new suite. The Windows run used the portable cluster. |

**Security results.** The local provider handled credentials. Duplicate registration and duplicate profile rows were rejected. Unauthorized, tampered, expired, logged-out and deleted-identity sessions were denied. Tests checked cookie attributes, absence of a raw token in session storage, sanitized responses, incorrect origin or missing custom header, profile owner manipulation, cross-user isolation and preservation of omitted fields. A two-tab test exposed a double redirect on logout. Reusing the same notification channel fixed it. The corrected test verified the initiating tab's confirmation and the other tab's loss of access.

**Performance review.** Each protected page requests one uncached profile including its completion value. Token lookup and canonical email lookup use indexed keys. Protected identity reads exclude the password hash. Partial changes use an owner-filtered update with returning data. Both engine pools have explicit limits. Password hashing is synchronous within the provider and has not been load-tested. No app-level profile cache was introduced. The final build reported compilation in 2.1 s, TypeScript in 4.1 s and static generation in 807 ms. These are tool durations. No page-speed, throughput, memory or API latency benchmark was collected.

**Limits.** The tested integration uses local FastAPI Users. External providers, email verification, recovery delivery, production rate limits, row-level security and deployment remain outside the verified scope. Screenshots were inspected for desktop registration and dashboard and the mobile profile. The broader product requirements remain in [traceability](requirements-traceability.md).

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
