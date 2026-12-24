# CareerPilot AI test results

## Phase 4 results

**25 December 2026 · Windows x64 · Intel Core i5-1335U · PostgreSQL 17.12 · Python 3.12 · Chrome.** The pre-change baseline passed 34 backend tests in 21.66 s, 3 health browser tests in 6.4 s and 8 account and resume browser tests in 47.3 s. Final local verification passed **46/46 backend tests and 11/11 browser tests**. The live model evaluations below are separate from these counts.

| Check | Observed result |
| --- | --- |
| `python -m pytest -q --tb=short` | 46 passed in 25.75 s including 12 new [RAG tests](../backend/tests/test_rag.py). Existing authentication, profile, resume, file safety and health checks passed. |
| `npm.cmd test` and `python -m tests.browser` | Health 3/3 in 6.1 s. Account and resume 8/8 in 51.9 s including upload, protected preview, corrections, replacement and recovery. No new product UI. |
| Database | Initial `CREATE EXTENSION vector` failed because the embedded server lacked vector.control. Verified the PG17 x64 community archive against its Git object and pinned digest. A disposable database accepted extension 1.0.0 and vector(384). `0004_rag_documents` is development head with no drift. Disposable upgrade, check, downgrade to 0001 and re-upgrade passed. Verified vector persistence and dimension guards in PostgreSQL. |
| Tooling | Ruff lint and format passed for 56 files. `python -m mypy` passed for 16 application modules. Package consistency, ESLint, TypeScript no-emit and production build passed. Verified model checksums and six development API paths. |
| Not run | Docker Compose and remote GitHub Actions. The Compose image now supplies pgvector. No remote or deployment verification. |

### Retrieval and grounding evaluation

The [offline harness](../backend/tests/rag_eval.py) uploads three generated two-page PDFs, confirms them and indexes six chunks in disposable PostgreSQL. It uses real local MiniLM-L6-v2, 384 dimensions, exact cosine ranking and Qwen2.5 1.5B Instruct Q4_K_M. Each answerable query has one expected source version, page and fact. See [metric definitions](testing-strategy.md#phase-4-retrieval-tests). A perfect single-hit result scores 0.5 at fixed precision@2 because the denominator is two.

| Run | Precision@2 | Recall@2 | MRR | Expected fact with correct citation | Correct abstentions |
| --- | --- | --- | --- | --- | --- |
| Calibration at 0.42 | 0.333 | 0.667 | 0.667 | 4/6 | 3/3 |
| Same calibration at 0.38 | 0.500 | 1.000 | 1.000 | 6/6 | 3/3 |
| Additional queries at 0.38 after grounding fix | 0.333 | 0.667 | 0.667 | 2/3 | 2/2 |

Correct calibration scores ranged from 0.3983 to 0.7361. The strongest incorrect candidate was 0.3395. A 0.38 development floor recovered university and sales-application evidence. These examples informed the threshold and are not independent accuracy estimates. On additional questions the system missed a PostgreSQL technology paraphrase. A graduation-year question retrieved an education line at about 0.70 without a year. Qwen initially returned that line, giving only 1/2 correct abstentions. A value-shape check now rejects such a response. The second split was reused after that fix. It is no longer an untouched test of grounding. Only one of its two missing-information searches was empty. All eight final citations matched retrieved source chunks.

### Phase 4 performance observations

Each column describes one local execution. Values in milliseconds are wall-clock observations. Loading time and concurrent machine activity can vary. No production speedup or capacity is inferred.

| Workload | Calibration · 9 queries | Additional · 5 queries |
| --- | --- | --- |
| Cold embedding batch of six spans, including initialization | 472.02 ms | 1618.75 ms |
| Mean of three warm batches of six spans | 20.42 ms | 106.77 ms |
| Mean confirmation through indexing over three PDFs, excluding upload | 58.43 ms | 105.90 ms |
| Mean search HTTP test-client latency including authentication | 27.40 ms | 43.80 ms |
| Mean query latency including retrieval, first model load and abstentions | 2000.87 ms | 2633.39 ms |
| SQL statements per search including session checks | 3 every time | 3 every time |
| Generation calls and total prompt / completion tokens | 6 calls, 665 / 36 | 3 calls, 336 / 20 |

MiniLM batches up to 16 spans and processes one query embedding per search. The successful duplicate-submission test performed one embedding call. Source text is reused. Model work runs outside the event loop and the database transaction. Exact ranking reads only authorized candidates. Six chunks do not justify an approximate index. Peak RAM, simultaneous user throughput, large-corpus latency, unattended worker recovery and real-world accuracy remain unmeasured.

**Security and limitations.** Anonymous and foreign operations, stronger foreign nearest neighbors, SQL-like and forged metadata inputs, private citations, unsupported quotes, invented references, embedded instructions, source revocation during inference, both trash levels, stale models, invalid vector shapes, database constraints, duplicate ingestion, expired leases and redacted provider failures were tested. The first llama-cpp-python 0.3.38 wheel failed on this CPU. The pinned 0.3.18 CPU build passed. The generator returns at most one selected source line. Citation validation proves source membership, not factual truth or full relevance. No personal resume or paid model API was used in the evaluation.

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
