# CareerPilot AI testing strategy

Use this plan with [AGENTS.md](../AGENTS.md), [requirements traceability](requirements-traceability.md) and the [roadmap](implementation-roadmap.md). The [test record](test-results.md) lists executed checks. Future coverage in this plan does not authorize work on another phase.

## Phase 10 release tests

Use the [runbook](deployment.md) and [verification commands](../README.md#phase-10-verification). Separate historic phase evidence from this run. Keep each browser mode sequential on a quiet workstation.

- [Operations tests](../backend/tests/test_operations.py) enumerate the actual API contract for anonymous denial and mutation origin checks. Also verify valid sessions with two owners in the domain suites. Exercise readiness loss, invalid deployment settings, redaction, fixed-window isolation and expiry, streamed and declared size limits, PDF actions, empty-library query calls and state cleanup on inference failure.
- [Live integration](../backend/tests/release.py) uses generated credentials, a synthetic PDF, real local adapters, TestClient, pgvector and both private export formats. Walk from registration to an approved schedule, completion, quiz failure and success, new lock, saved interview, explicit recommendation approval, assistant citations and dashboard. Close services before the paired backup. Restore into a different disposable database and storage root, check drift, revoke sessions, sign in and recheck permissions and history.
- [Role rehearsal](../backend/tests/staging.py) starts an independent temporary PostgreSQL instance, migrates, adds test-only privilege drift, reapplies the migration and checks effective runtime privileges. Exercise deployed settings, real inference, readiness, the complete student journey and logout under the restricted role. This is separate from Compose startup and TLS.
- Replay a submitted question and compare its server request IDs with its committed run events. Expect a single progression through retrieval, generation and completion. Exclude the client submission ID, message and URL parameters. Reject the owner username and the migration-only variable in deployed API configuration.
- Build Next.js and run [the offline scan](../scripts/check_release.py) on tracked and nonignored worktree files and both release trees. Check local credential values and known token, private key, grading and prompt patterns. Keep matches private. Pattern checks cannot certify absence of secrets or inspect Git history.
- Verify the dashboard again after a saved application update. Check keyboard focus, skip navigation, semantic forms, alerts, mobile width and persistence in Chrome. Inspect contrast of text and interactive boundaries. Record gaps in manual assistive-technology, device and browser coverage. Verify every score independently and rerun the prior live evaluations separately.

## Testing architecture

| Layer | Tools and location | What to verify |
| --- | --- | --- |
| Python logic and contracts | pytest, Pydantic and [backend tests](../backend/tests/test_foundation.py) | Validate settings, schema boundaries and deterministic rules. Include invalid inputs and failure behavior. |
| HTTP API | FastAPI TestClient with HTTPX2, pytest | Exercise the app factory and lifespan. Check responses, headers, CORS, OpenAPI, allowed methods, validation and sanitized errors. |
| Persistence | PostgreSQL, SQLAlchemy, psycopg and [Alembic](../backend/migrations/env.py) | Run queries against a real development database. Check upgrades, revision and schema drift. Test schema changes and recovery in an isolated database. |
| Browser integration | [Playwright configuration](../frontend/playwright.config.ts) and [browser suite](../frontend/tests/health.spec.ts) | Exercise Next.js through the browser to FastAPI and PostgreSQL. Check displayed values against the response, loading, failure, retry and mobile layout. Review screenshots for overlap. |
| Code quality | Ruff, ESLint, TypeScript and Next.js | Check Python lint and formatting, frontend lint, types and the production build. Review dependency compatibility and any warnings. |
| Operations | [Compose](../infra/docker-compose.yml) and [GitHub Actions](../.github/workflows/foundation.yml) | Verify the stack in a clean environment and retain the workflow result. Record configuration and execution separately. |

## Phase 2 account tests

- [API and security tests](../backend/tests/test_accounts.py) run with pytest and a genuine FastAPI Users provider. The [database fixture](../backend/tests/database.py) creates a randomized PostgreSQL database on loopback, upgrades, checks drift, downgrades and upgrades again. It removes only the test database it created. Use a development role with database creation privileges.
- [Browser tests](../frontend/account-tests/accounts.spec.ts) use the production build and isolated services on ports 3100 and 8100. After `npm run build` in `frontend`, run `python -m tests.browser` in `backend` with the virtual environment activated. Set `BROWSER_CHANNEL=chrome` to use installed Chrome or install Playwright Chromium. The [runner](../backend/tests/browser.py) sets a 25-second session lifetime for this suite only.
- Check rejected registration values, case-insensitive duplicates, failed authentication, cookie flags, replay, tampering, server expiry, cross-user requests, forbidden owner fields, missing credentials, deleted identities and CSRF denials. Exercise a protected page in two tabs and confirm both lose access on sign-out.
- Use generated credentials and synthetic profile details. Keep secrets out of screenshots and reports. Run the separate Phase 1 suite with `npm test` and the normal development services. Check workflow execution independently of local runs.

## Phase 3 resume tests

- Use [generated PDF fixtures](../backend/tests/sample_pdf.py) and the [resume suite](../backend/tests/test_resumes.py). Exercise the real parser with multiple pages, empty pages, labeled facts, missing values, malformed bytes, spoofed MIME, traversal names, active content, encryption and resource limits. Keep personal resumes out of the repository, logs and screenshots.
- Test the owner, a second user and an anonymous client through FastAPI. Check both parent and child access, metadata-only pagination, duplicate names, distinct replacements, preview headers and bytes, draft and confirmation persistence, failed extraction and retry, and deletion and restoration. Force timeout and commit failure. Inspect the temporary directory for incomplete files and the database for partial writes.
- Run the account browser runner against a fresh build. It provisions a separate temporary storage root. Verify library navigation and empty state, hold a real upload to observe progress, inspect the preview response, edit and reload, replace, trash, restore and check the original confirmation. Cover invalid uploads, save failures, narrow screens and anonymous URLs separately. Run both prior regression suites.
- Measure only observed workloads. Review upper bounds, cleanup, transaction duration, deferred columns, list queries and PDF delivery. A passing synthetic suite does not measure extraction accuracy, production throughput or peak memory.

## Phase 4 retrieval tests

Use the [RAG tests](../backend/tests/test_rag.py) for routine CI. The suite injects deterministic embedding and answer doubles at the adapter boundary. It runs real migrations, authentication, synthetic PDF processing, pgvector persistence and exact SQL. A missing extension is a setup failure. Test mode disables configured local models unless explicitly injected. Never replace SQL with an in-memory ranking implementation.

- Check normalized spans, offsets, short and repeated content, overlap, stable identifiers, dimensionality, context budgets and ranking metrics. Force provider failures and invalid outputs. Verify retry limits, duplicate submissions, expired leases, legacy version backfill and explicit model changes.
- Give a different account the highest-scoring chunk and require top-1 to return the weaker authorized candidate. Test foreign status, ingestion, filters, citation IDs, nonexistent references, source revocation during inference, both trash levels, draft edits and restoration. Include SQL-like input and instructions embedded in documents.
- Keep live evaluation separate. With optional weights installed, run `python -m tests.rag_eval` and `python -m tests.rag_eval --holdout` from `backend`. The [evaluation harness](../backend/tests/rag_eval.py) uses an isolated database and temporary files, with three synthetic two-page resumes. It records embedding and API durations, SQL counts and local generation tokens. No external service receives evidence.
- Score each answerable query against one expected version, page and fact. Precision@2 uses two fixed slots per query, counting unfilled slots as misses. Recall@2 is the fraction returning the expected hit. MRR averages reciprocal first relevant rank with zero for misses. Separately check the returned answer text and citation, unsupported-query abstention and the number of empty searches. Do not tune the threshold on the second set. Log any behavioral changes prompted by its failures.

## Phase 5 matching tests

Use [test_jobs.py](../backend/tests/test_jobs.py) for deterministic classification and API tests with provider doubles. Use synthetic PDFs, PostgreSQL, real sessions and the compiled graph. Check scope before ranking, trash, citation invalidation, foreign parents and children, repeat keys, leased work, source changes, provider and transaction failure, invalid JSON and injection. Require independent evidence for every supported part. Verify confirmation creates a separate report. Keep personal documents out of all fixtures.

Run [the local evaluation](../backend/tests/job_eval.py) separately. Measure exact role, company and summary plus text, category and importance for each of seven requirements. Use the Phase 4 fixed-slot precision, recall and MRR definitions on the six answerable queries. Verify cited version, page, expected text and page membership, classification against the labeled fixture and recommendation template against expected class. The template check measures consistency only. Collect SQL through the async engine, including authentication and all graph stages through completion, excluding setup and report reads. Measure wall time around extraction, embedding, search excluding embedding, classification and the complete TestClient request including background work.

Run the [Chrome jobs journey](../frontend/account-tests/jobs.spec.ts) with `python -m tests.browser --jobs` after the production build. This separate mode injects the installed local models into the disposable API and gives the browser a five-minute session. Default account mode still tests 25-second expiry. Check the real progress state, category counts, page references, saved confirmation, original report, review and retry with a different exact version, mobile width, access denial and validation errors. Neither live-model command belongs in ordinary model-free CI.

## Phase 6 learning tests

Run [test_learning.py](../backend/tests/test_learning.py) with the standard backend suite. Use generated PDFs, real reviewed P5 matches and isolated PostgreSQL with pgvector, replacing only the model adapters. Check matched suppression, unsupported components of partial matches, explicit missing and each unverified answer against the unchanged report. Exercise required and preferred ordering, multiple parents, cycles, tight budgets, 48 topics, 180 days, duplicate and malformed choices, timestamps, concurrent writes, transaction failure, archived progress, stale approvals, replay, trash, unknown IDs, CSRF, foreign accounts and isolated study citations. Confirm only approved text is indexed. Include full completion and reopening after dismissing all prior tasks.

Run [learning_eval.py](../backend/tests/learning_eval.py) with the local providers. Instrument SQLAlchemy on the async engine and use wall time around TestClient operations, including authentication and synchronous test waiting for background completion. Isolate the planner choice step and record Qwen usage after match setup. Verify two expected skills, a two-week schedule, resource scope, effort limits, one approval and one completion. Reuse the exact fixture after changing the read path. Measure each run separately.

The [live Chrome suite](../frontend/account-tests/jobs.spec.ts) now also exercises anonymous learning access and login through report selection, optional clarification, invalid and valid preferences, draft review, editing, ordering, dismissal, approval, progress, refresh, saved plan navigation and reopening. Inspect desktop and 375 px captures. Run the three browser suites sequentially with the commands in the [README](../README.md#verification-and-migrations).

## Phase 9 tracker and chat tests

Use [the Phase 9 commands](../README.md#applications-and-career-assistant) after building Next.js. Keep test services on loopback. [Backend tests](../backend/tests/test_career.py) use disposable PostgreSQL, the actual migration chain, private fixtures, pgvector, real sessions and deterministic provider adapters. Recheck the following before changing these workflows.

- Verify anonymous and foreign access, missing IDs, wrong origins, invalid stages, clean links to visible jobs and ready versions, replayed submissions, concurrent events, stale approval and deletion. Check stage history and the day 0, 7 and 8 boundaries.
- Compare filtered and sorted pages with owner totals. Distinguish a suggestion from an update. Verify no write occurs until approval. Never add email or application submission to test fixtures.
- Validate question length, idempotent retries, paging, malformed model choices, conflicting facts, injection attempts, forged citations, source withdrawal and provider failures. Confirm an expired run returns an interruption code.
- Run [Chrome with local providers](../frontend/account-tests/career.spec.ts) separately. Exercise two accounts, a confirmed original, a failed transport, a cited answer, a second conversation and a 375 px viewport. An isolated account should get no evidence. Inspect the captures before another account suite replaces them.
- Time five reads of ten applications and five reads of one question and reply. Count SQL statements including authentication. Compare like workloads, record competing CPU work and avoid timing thresholds. Rerun the full earlier suites, including the six-score matrix.

## Phase 8 interview tests

F22–F23, AC-15 and S01–S06 use [the interview contract](architecture.md#interview-coach). See [commands](../README.md#interview-coach) and [recorded results](test-results.md#phase-8-results).

1. Run [deterministic tests](../backend/tests/test_interviews.py) with a disposable PostgreSQL database. Cross the four modes with three levels. Check count bounds, categories, repeated choices, guidance privacy, strict scores, answer IDs, uncertainty, grounded corrections and repeated weak topics. Reject malformed model replies, instruction overrides and unsafe claims.
2. Use the real API and graphs with synthetic users. Exercise unauthenticated reads and starts, guessed and hidden source IDs, stale profile review, cross-owner answers, feedback, decisions, filtering and pagination. Race identical submissions and duplicate practice approvals. Verify rollback or safe rejection for stale, abandoned and completed transitions. Fail both graphs, retry the same session and check the saved answers and one result.
3. Check JD and confirmed resume context through the actual matcher, P6 gaps and owner-filtered study retrieval. Confirm that existing tasks block duplicates, dismissal preserves plan content and trash hides the session. Match settings before interpreting score changes.
4. Run [live measurement](../backend/tests/interview_eval.py) with installed local models. Use synthetic text and approved notes. Measure admission separately from graph work because TestClient waits for background tasks. Count SQL statements, generation calls and tokens. Record CPU contention and distinguish this small smoke test from a quality benchmark.
5. Run [the Chrome journey](../frontend/account-tests/interviews.spec.ts) against a production build, ephemeral API and real local models. Check empty, planning, transport failure and retry, mobile width, refresh, evaluation, feedback, task acceptance, completion and reopening the session. Run the earlier suites separately. Review model accuracy with representative examples before deployment.

6. Reproduce stale index publication, competing start/retry/final submission, interrupted work arriving after a retry, full focus lists alongside JD criteria and case changes across comparable topics. Submit ten answers and replay the last request. Assert one model plan, ten reviews and distinct saved IDs. Check all routes anonymously and all mutations with a disallowed origin. Verify setup limits, rubric visibility and resuming from history. The isolated browser runner waits up to 120 seconds for a connected API on cold startup. This does not change product timeouts.

7. Run `python -m tests.interview_eval --contrast` with local Qwen. The same SQL question gets a direct answer with an example and an unrelated answer. Both require low confidence without a reference. Require a higher total for the relevant response. This regression checks one pair and cannot establish calibration. Preserve older results and creation replay across rubric changes.

## Phase 7 tailoring tests

Use [test_tailor.py](../backend/tests/test_tailor.py) for F15–F21 and AC-06 through AC-14. The normal pytest run replaces only the inference adapters for the successful path. Use the real review, matching, graph, migrated PostgreSQL, private temporary storage and both document renderers. Exercise stale confirmations, a different original with a stronger skill, corrected fields, profile changes, injected text, snapshot drift and loss of the index during export. Change individual fields, metrics, dates, keys and qualifications in a draft and require rejection. A failed render, write or validation must expose neither a preview nor a quiz.

Use the [six-score matrix](requirements-traceability.md#quiz-matrix) with a fresh locked version for each score. Only the backend test helper reads the disposable key. Assert the exact public schema, server score, persisted history, idempotent replay and PDF and DOCX authorization. Check wrong option membership, foreign accounts, direct requests, forged fields, failed commits, malformed keys, four simultaneous passes, the temporary request limit, stale answers, old versions, private path guesses and missing or replaced bytes.

After a production build, run `python -m tests.browser --jobs` in the backend environment. The [Chrome journey](../frontend/account-tests/jobs.spec.ts) reads the rendered resume and job classifications to answer questions. It checks the empty submission, a 3/5 then 4/5, both downloads, regeneration, a 375 px quiz, previous feedback and an edited version. Do not include a grading key in browser code. Run the other browser suites separately.

Run [tailor_eval.py](../backend/tests/tailor_eval.py) with the installed CPU models. A fresh process creates one synthetic matched resume before measurement. Clear usage and attach the async engine SQL counter after setup. Record wall time, statement count and response bytes separately for generation including background completion, preview, quiz, one 4/5 attempt and each export. Exclude setup, status and test-only answer selection. Repeat the same workload after changes and report model token use independently of SQL counts.

## Running and interpreting checks

1. Follow the [setup guide](../README.md#first-time-setup). Use a development database and non-sensitive fixtures. Never stop a shared service or run destructive tests against production.
2. Run the [verification commands](../README.md#verification-and-migrations). Keep PostgreSQL running for backend tests. TestClient starts the ASGI application in process. For browser tests, start FastAPI separately. Playwright starts Next.js or reuses an existing local dev server.
3. Verify the health body as well as the HTTP status. An API can return HTTP 200 while PostgreSQL is unavailable. Interrupt a browser request to test failure handling, then restore access and verify a real successful response. Never substitute a fabricated success response.
4. For a database outage drill, stop only the isolated test cluster, observe the API and UI, restore the cluster even on failure and recheck connectivity. Keep this manual result separate from automated test totals.
5. Record the environment, commands, counts, observed failures, fixes, final outcomes and remaining gaps in [test results](test-results.md). Update affected requirement IDs. A skipped, blocked or unexecuted check stays unverified.

## Phase coverage

Phase numbers follow the implementation prompts. The PDF uses a different sequence, mapped in the [roadmap](implementation-roadmap.md#sequence-and-dependencies). P1 and P2 have local execution evidence.

| Phase | Requirements | Minimum checks for that phase |
| --- | --- | --- |
| P1 · Foundation | F01, S01, S02, S05 | Verify configuration, startup, live status, DB loss and recovery, migrations, CORS, safe errors, responsive UI, browser retry, lint and build. Track Compose and CI separately. |
| P2 · Identity | F02–F04 | Test registration, login, logout, session expiry, onboarding, profile persistence, dashboard navigation and denial of anonymous and cross-user access. |
| P3 · Resume library | F05–F07 and source metadata for F08 | Test valid, malformed, oversized and scanned PDFs, evidence locations, corrections, private retrieval, replacement and restorable trash. Leave retrieval evaluation to P4. |
| P4 · Retrieval | F08–F09 | Check ingestion, embeddings, scope before ranking, relevant and irrelevant results, missing evidence, invalid citations, malicious document instructions and isolation. |
| P5 · Matching | F10–F12 | Verify JD extraction, all four evidence labels, ambiguous and missing facts, saved input versions and any documented scoring formula. |
| P6 · Learning | F13–F14 | Verify time constraints, plan review, task edits, ordering, completion, persistence and confirmation before regeneration. |
| P7 · Tailoring and quiz | F15–F21 | Reject fabricated claims and leaked keys. Test exactly five questions, every score in the [quiz matrix](requirements-traceability.md#quiz-matrix), retries, tampering, direct export requests, foreign IDs and version isolation after edits or regeneration. |
| P8 · Interviews | F22–F23 | Test question grounding, saved answers, rubric feedback, uncertainty, history and isolation. |
| P9 · Applications | F24–F25 | Verify owner-scoped CRUD, filters, deadlines, event history, linked versions and user control over suggested actions. |
| P10 · Assistant | F26–F27 | Check scoped conversations, supported citations, conflicting evidence, restricted tools and confirmation before important changes. |
| P11 · Integration and release | F01–F27, S01–S07 | Run the full regression and security suites, [AC-01 through AC-18](requirements-traceability.md#acceptance-index), primary user journey, staging migrations, recovery, deployment and operational checks. |

## Cross-phase review

- For protected flows, use an anonymous client and two independent users. Test direct API access and linked records as well as visible controls.
- For AI workflows, use reviewed examples with known evidence. Record dataset scope, model and prompt versions, evaluation method, failure cases and limitations. Check unsupported claims and injection resistance.
- For UI changes, inspect keyboard access, accessible names, contrast and responsive layouts alongside browser assertions.
- For performance changes, identify the relevant workload and metric, record comparable before and after measurements, and repeat correctness checks. Keep tool durations, configuration limits and user-facing measurements separate.
- Fix regressions and rerun affected checks. Mark a product feature verified only when the UI, backend, persistence, authorization, failure behavior and relevant tests have all been exercised.
