# CareerPilot AI test results

## Phase 10 results

**1 January 2027 · Local integration passed. Production approval is pending.** See the [commands and outputs](phase-10-verification.md), [exact file inventory](phase-10-verification.md#file-inventory), [requirements](requirements-traceability.md), [decisions](decisions.md) and [deployment instructions](deployment.md). This run uses Windows x64, Python 3.12, Node 24, Next.js 16.5.3, Chrome, PostgreSQL 17.12 with vector 1.0.0, CPU MiniLM and Qwen2.5 1.5B Instruct Q4_K_M. Synthetic records only. Earlier phase results below are separate.

### Integration and acceptance

The [live API journey](../backend/tests/release.py) used real FastAPI routes through TestClient, persistent PostgreSQL records, real model adapters and a temporary private directory. [The staging harness](../backend/tests/staging.py) repeated that journey on an independently initialized cluster under restricted grants. Chrome used real loopback HTTP services. Deterministic tests inject controlled model outcomes for edge cases. No model fixture serves a browser journey.

| Module | Local evidence and scope |
| --- | --- |
| 1. Authentication and Student Profile | F02–F04, AC-01. Register, sign in, edit, reload and log out. Tampered, expired, revoked and foreign sessions denied. Broader profile fields and settings remain outside this review. |
| 2. Resume Library and PDF Parsing | F05–F07, AC-02. Upload, parse, confirm, replace, trash and restore. Reject wrong type, size, signature and active content. D18 retains private trash. |
| 3. RAG Infrastructure | F08–F09, AC-17. Verified real indexing, owner filtering before vector ranking, page references, withdrawn sources, empty results and invalid citations. See holdout miss below. |
| 4. JD Analyzer and Job Matching | F10–F12, AC-03–04. Paste, analyze and save a match. Inspect explanations and correct an incomplete input. Reported counts only. |
| 5. Skill Gap Analysis | F11–F13, AC-04. Covered all four evidence labels and an explicit student clarification. An empty search remains unverified. |
| 6. Learning Roadmap | F13–F14, AC-05. Review, approve and complete a task. Saved progress survived recovery. |
| 7. AI Resume Tailor | F15–F18, AC-06–08. Confirmed sources, support checks, blocked unsupported claims, locked preview, source revision checks and fresh versions. |
| 8. Five-question quiz and download | F19–F21, AC-09–14. All six independent scores, repeated and concurrent submissions, direct downloads and version isolation passed. |
| 9. Interview Coach | F22–F23, AC-15. Saved five answers with real evaluation, feedback and approved practice. Deterministic cases cover ten answers, stale jobs, replay and retry. |
| 10. Application Tracker | F24, AC-16. Linked job and tailored version, stage, round, milestone, dashboard, deadline filters, owner checks and deletion. |
| 11. Application Agent | F25, AC-16 and AC-18. Review left the record unchanged until explicit acceptance. Tests cover revision checks, stale advice and owner isolation. No external action. |
| 12. Career Assistant | F26–F27, AC-17 and AC-18. Resume and interview citations, saved conversations, source withdrawal, missing evidence, second user, interruption and replay. No write or communication tools. |

### Security and reliability

- The starting tree already included the request limiter, PDF checks, safe error boundary, readiness, release scan and deployment templates. Preserved these and verified them. The API inventory exercised 85 protected operations without a session and 45 writes with a foreign origin. Separate domain tests cover actual two-owner relationships. This is regression coverage, not an independent penetration assessment.
- The deployment template allowed API configuration with the migration identity. It also left inherited PUBLIC table permissions and pre-existing direct schema creation privileges outside its reset. The API now rejects the named owner and migration-only variable. An isolated rehearsal deliberately introduced two excess grants, reran migration and checked effective privileges. The runtime role could not create schemas, create objects in the public schema, create temporary tables, update the superuser flag or modify existing quiz, attempt or grant rows. The review found no evidence of a prior disclosure.
- The five-question projection contains no correct choices or keys. The backend saved attempts, denied 0–3 and granted 4–5 only on the matching version and owner. The two private formats require a matching pass and grant. Malformed private grading, fake flags, replay, missing files, rollback, edited and regenerated versions were exercised. A later failure does not revoke an existing historical pass.
- Scoped retrieval, prompt delimiters, structured output validation and deterministic writes were reviewed alongside injection tests. Explicit interview feedback no longer defaults to tracker evidence. No public providers, uploads to third parties or automatic applications were introduced. The PDF worker uses a restricted environment, page, character, decompression and time limits. It has no hard process memory cap, antivirus service or OS-level isolation.
- Request IDs now correlate with six workflow event families after commit. A replay kept one run and one event sequence while the request IDs differed. The redaction tests exclude supplied marker data, input IDs, paths and query text from structured events. The scan checked local credential values, key and token patterns, grading fields and prompt markers. The standalone build scan covered 239 repository and 710 generated static/server files. No matches. This excludes Git history, arbitrary encoded secrets, OS telemetry and external log collectors.
- Reviewed owner predicates, composite constraints, request sizes, pagination, SQL counts, model budgets, timeouts and duplicate execution. Retained the current indexes and exact search. The version-history list can still grow without a page limit. The one-process queue, per-process throttling, delayed cancellation of native calls, crash recovery and file reconciliation need workload and operational review before scaling.

### Verification and recovery

Ruff lint and format passed across 114 files, mypy across 61 configured sources and pip check passed. **210/210 pytest tests and 18/18 distinct Chrome tests passed.** ESLint, standalone TypeScript and production builds passed. Browser totals include health (3), accounts and library (8), matcher through downloads (5), interviews (1) and tracker plus chat (1). The tracker/chat test passed again after improving placeholder contrast. Reviewed 375 px roadmap, tracker and chat screenshots. The browser checked keyboard focus, skip navigation, form names, alert states, responsive width and saved dashboard counts. The shared muted color on white computes to 5.86 to 1. No comprehensive accessibility certification, screen reader, real mobile device or cross-browser run.

Alembic saw head `0009_career` and no drift. Disposable databases upgraded from empty to head, checked drift, downgraded to `0001_foundation`, then re-upgraded to head and checked again. No schema changes were needed. The native rehearsal stopped API writes, archived a 104794-byte custom dump, copied private storage, restored into another fresh database and directory, checked drift, removed restored sessions and signed in again. Original preview, authorized PDF/DOCX, denied regenerated exports, plan progress, interview feedback, conversation citations, approved action and dashboard survived. The full exercise took 279.6 s including inference. This does not measure a recovery objective.

Both Compose definitions passed quiet validation. The standalone Next.js server reached a real API over loopback and correctly excluded operator readiness from the web proxy. The staging role rehearsal passed startup inference, all four readiness checks, session handling and the student journey. Docker Engine and WSL were unavailable. Container builds, Linux wheel installation, volume ownership, container backup and rollback, reverse proxy, HTTPS, remote CI and actual alert delivery remain unverified. The new CI image job is a build check only.

### Model and performance evidence

All timings are local observations with synthetic inputs. Other checks overlapped some samples. TestClient waits for background completion. These are neither service-level targets nor throughput measurements.

- Empty resume library, five warm calls per revision to the same retrieval function using real MiniLM and PostgreSQL. Baseline `67ca0c2` used five embeddings and ten SQL statements, median 15.79 ms (14.47–20.07). The working tree used zero embeddings and ten SQL statements, median 6.77 ms (6.05–7.59). Both returned empty evidence. This only measures the empty scope. Populated scopes pay an additional eligibility query.
- RAG at k=2, cutoff 0.38. Development had 6/6 grounded, 3/3 abstentions, precision 0.50, recall and MRR 1.00. Holdout had 2/3 grounded, 2/2 abstentions, precision 0.33, recall and MRR 0.67. The listed database technology was missed. Search used three statements per request, with means of 52.24 and 67.71 ms. Mean query times were 3278.39 and 2210.42 ms. Six and three Qwen calls used 701 and 356 tokens respectively.
- Matching on one labeled job produced 24/24 extracted fields, 7/7 classifications, 7/7 recommendation templates and 5/5 valid citations. Six evidence targets ranked first. Total 12742.08 ms, 20 statements and 242 tokens, including 12320.54 ms extraction.
- Learning produced four tasks over two weeks, 70 minutes and two owned citations. Generation took 4150.25 ms, 22 statements and 164 tokens. Completion took 41.58 ms and eight statements.
- Tailoring verified four fields. Generation took 5103.05 ms, 21 statements and 181 tokens. Preview, quiz, attempt, PDF and DOCX took 50.79, 29.12, 55.60, 43.53 and 26.15 ms with 4, 4, 9, 4 and 4 statements respectively.
- Interview planning took 9764.6 ms and five-answer evaluation took 103477 ms. Admission took 52.2 and 31.8 ms respectively. The mixed session used six calls and 2460 tokens. History and feedback took 39.4 and 85.6 ms. The contrast test scored the relevant SQL answer 10/10 and the unrelated answer 0/10, both with low confidence. One pair cannot establish grading accuracy.
- Five authenticated reads per endpoint on a ten-record tracker and a two-message chat with a citation used four and six statements per read. Medians were 38.6 and 36.2 ms respectively. The fixture uses deterministic model adapters and real PostgreSQL.

### Release decision

Keep Phase 10 open for private HTTPS staging and operational approval. Follow the [deployment and recovery runbook](deployment.md). Before handling private student data, validate storage isolation outside synchronized folders, restore on target infrastructure, dependency provenance, edge throttling, log retention and monitoring. Resolve retention and erasure policy, review row-level security and recovery objectives, and broaden model quality evaluation. No production deployment, external communication, commit, push, redesign or subsequent phase was performed.

## Phase 9 results

**30 December 2026 · Windows x64, Python 3.12, PostgreSQL 17 with pgvector, Next.js 16.5.3 and Chrome.** Local synthetic data only. See the [39 changed paths](requirements-traceability.md#phase-9-files), [API and privacy contract](architecture.md#applications-and-career-assistant), [test method](testing-strategy.md#phase-9-tracker-and-chat-tests) and [setup](../README.md#applications-and-career-assistant). Earlier sections are historical.

### Tracker and chat verification

- The initial working tree was clean. Schema inspection found revision 0008 and no tracker or chat tables. The fixture upgraded, checked drift, downgraded to 0001 and upgraded again on temporary databases. The local development database was then upgraded to 0009_career. Alembic current reported head and check found no new operations.
- An initial 174/174 earlier tests passed in 135.21 s. The first new suite passed 19/21. A generic skill summary beat matching PDF evidence, and a progress query returned one application instead of aggregate totals. Both cases passed after ranking changes. The combined 198/198 pass in 214.65 s preceded the additional learning and feedback test. The expanded focused suite passed 25/25 in 33.72 s.
- Run the final backend checks from the root with `backend\.venv\Scripts\python.exe -m ruff check backend/app backend/migrations backend/tests scripts` and the same paths with `ruff format --check`. From backend use `.\.venv\Scripts\python.exe -m mypy`, `.\.venv\Scripts\python.exe -m pip check` and `.\.venv\Scripts\python.exe -m pytest -q --tb=short --durations=5`. Ruff passed across 108 files after import and regex fixes. Mypy passed 55 files. Pip check passed.
- Frontend commands from frontend were `npm.cmd run lint`, `npm.cmd run build` and `.\node_modules\.bin\tsc.cmd --noEmit`. Fixed internal navigation lint errors. The initial build succeeded. Windows then denied removal of a generated directory on rebuild. Preserved the old cache as `.local/pre-career-build-cache`. The clean rebuild passed including integrated TypeScript and 20 generated pages.
- Chrome commands from backend with BROWSER_CHANNEL set to chrome used `.\.venv\Scripts\python.exe -m tests.browser` with no flag, then separately with `--jobs`, `--interviews` and `--career`. Accounts and resumes passed 8/8 in 1.1 min. Jobs, learning, tailoring and the version-specific quiz passed 5/5 in 2.4 min. Health uses `npm.cmd test` from frontend with FastAPI on port 8000.
- The new journey initially stopped at a status selector, then a navigation race, ambiguous deadline text and a populated textarea selector. Role-based selectors and explicit navigation waits resolved these failures. The first complete two-account run passed 1/1 in 31.4 s with installed MiniLM and Qwen. Inspected both 375 px screenshots. The initial cited answer included only one programming language. A follow-up change includes the same version’s other reviewed skills and strengthens the assertion.

The final full backend run passed **199/199 in 227.02 s** including 174 earlier cases and 25 Phase 9 cases. The six-score matrix passed. The interview journey passed 1/1 in 1.9 min. Final ESLint and standalone TypeScript checks passed. A targeted scan for the private grading key field and chat prompt markers found no matches in frontend source or compiled server and static bundles. This checks only the named patterns.

The strengthened Phase 9 Chrome repeat passed **1/1 in 32.1 s**, including Python, SQL and FastAPI in the cited reply. Health passed 3/3 in 23.9 s. The final browser count is **18/18 distinct cases**, with 17 earlier tests and one new journey. Repeated executions do not increase this count. AC-16, AC-17 and AC-18 passed on the local fixtures. The local migration, test suite and development builds do not certify production readiness.

### Grounding and isolation

AC-16 covers CRUD, status history, milestones, dashboard counts, filters, linking, duplicate submissions, approval and stale updates. AC-17 covers authenticated personal retrieval, cross-account isolation, forged or withdrawn references, private note and confirmed resume vectors, and real citations. AC-18 covers domain runs plus the new receipt, queued reply, status polling, safe failure, expiry and explicit retry. These are local fixture passes. The backend also exercised active learning tasks, clarification-derived practice topics and completed interview feedback. No grading key or model output is used for authorization.

An initial local Qwen probe abstained on two supported inputs with a multi-selection grammar. Restricting Qwen to one line number and assembling related evidence in code returned a cited resume fact, a cited profile fact, a general practice tip and an abstention for an unsupported salary question on the four development inputs. These reused examples are not a held-out accuracy measurement.

### Phase 9 performance

The [measurement test](../backend/tests/test_career.py) times five FastAPI TestClient GETs including session verification against disposable PostgreSQL. It counts SQL statements via the async engine and uses deterministic adapters to prepare a ten-application list and a conversation with one question and one answer. The first focused run and a later run with the same fixture are shown separately.

| Workload | Initial statements and median | Repeat statements and median | Repeat range |
| --- | --- | --- | --- |
| Overview with summary | 4 · 8.8 ms | 4 · 27.7 ms | 22.7–33.4 ms |
| Conversation with citation | 7 · 12.0 ms | 6 · 28.6 ms | 23.5–40.4 ms |

The repeat reused the already selected run instead of querying it again. The repeat overlapped Chrome regression work. Latencies increased and machine load differed. No speed improvement is established. List projections omit long notes and rounds. Citation checks batch references by type. Structured queries avoid model arithmetic. The document path reuses one embedding across eligible scopes.

After Chrome exited, a standalone repeat with `python -m pytest -qs tests/test_career.py::test_measure_reads --tb=short` passed. Overview took 22.5–39.2 ms with a 25.0 ms median and four statements. History took 33.7–42.7 ms with a 40.1 ms median and six statements. Five samples per endpoint are insufficient to characterize throughput or tail latency.

**Limits.** Keyword routing, a bounded record window and extractive local generation can miss relevant details. Conflict checks cover known structured discrepancies, including graduation years and duplicate company/role statuses. They do not resolve arbitrary contradictory prose. Source checks verify authorization and provenance. Student entries and general guidance can be wrong. No shared knowledge base was added. No testing of production retention, sustained load, large libraries, model accuracy on real student records, non-Chrome browsers, remote CI, Docker or deployment. No external actions, reminders or broad redesign.

## Phase 8 results

**29 December 2026 · Windows x64, Python 3.12, PostgreSQL 17 with pgvector, Next.js 16.5.3, Qwen2.5 1.5B Instruct Q4_K_M and MiniLM-L6-v2 on CPU.** These are local synthetic checks of the uncommitted Interview Coach. See [files](requirements-traceability.md#phase-8-files), [contract](architecture.md#interview-coach), [method](testing-strategy.md#phase-8-interview-tests) and [commands](../README.md#interview-coach). The Phase 1–7 sections below are historical.

### Interview checks

Four new tests failed before the fixes. Five selected topics dropped the last focus when a JD criterion was reserved. Lowercase spelling hid a previously weak topic. Retrying could overlap an active run. A changed resume index could still publish a plan. The first rerun passed 35 cases with ten fixture errors when PostgreSQL hit a statement timeout creating the vector extension. The unchanged migration and timeout passed on retry. All 45 interview cases then passed in 104.37 s. The subsequent suite adds anonymous and origin checks, expiry and late writes, ten-answer replay, role-only prompts and unsafe study material.

The production build, integrated TypeScript, standalone `tsc --noEmit` and ESLint passed. One Python import ordering issue was corrected. Ruff lint and format checks passed across 96 files. A search of application code and production static and server bundles found neither interview prompt opening, the evaluation excerpt key nor the private quiz key marker. This checks known strings only.

| Verification | Result |
| --- | --- |
| Backend regression | `python -m pytest -q --tb=short --durations=5` first passed 172/173. The synthetic PDF upload in `tests/test_rag.py::test_real_database_and_review` hit the parser limit. It passed alone in 24.34 s and the unchanged full rerun passed 173/173 in 637.31 s, including the 120 earlier cases and 53 interview cases. No parser limit change. |
| Final interview checks | After the grading revision and one new upgrade regression, `python -m pytest -q tests/test_interviews.py --tb=short --durations=3` passed 54/54 in 96.66 s. The full run preceded this revision. |
| Persistence and tools | Development `alembic current` reported `0008_interviews` and `alembic check` found no drift. Disposable PostgreSQL passed upgrade, drift check, downgrade to 0001 and re-upgrade. Mypy passed on 45 configured files and pip check found no broken dependencies. Final Ruff, ESLint and standalone TypeScript checks passed. |
| Earlier Chrome journeys | With `BROWSER_CHANNEL=chrome`, `npm.cmd test` passed 3/3 in 28.9 s. `python -m tests.browser` passed 8/8 in 2.3 min. `python -m tests.browser --jobs` passed 5/5 in 4.3 min including learning, 3/5, 4/5, two exports and fresh locks. |
| Interview Chrome | The first cold isolated API missed its startup deadline. The harness now waits up to 120 s for real connectivity. The next run reached registration but checked the notice before the redirect settled. Stopped the stalled disposable Next.js process and added an explicit URL wait. `python -m tests.browser --interviews` then passed 1/1 in 3.8 min on the initial rubric. Inspected the 375 px question and feedback captures. |

### Feedback quality and privacy

**AC-15 passed locally.** The coach-v2 Chrome repeat passed in 2.2 min. Its generic responses and one skip still received zero. The final test supplies a direct explanation and example for the first SQL question, keeps one explicit skip and asserts a positive total no higher than 80. This run passed 1/1 in 2.4 min and showed 20/100. The browser also verified a four-question setup rejection, progress, a network error with preserved input, refresh and resumption from history, five reviews, practice acceptance, completion and a reopened transcript. The final Chrome total is 17 distinct tests across four suites. Repeated runs do not increase that count.

The first successful browser journey scored the SQL fixture zero. A direct check found that the local model returned five zeros for both a relevant explanation with an example and a completely unrelated answer. The revised schema requests one answer-specific observation before scores and uses explicit rating examples. `python -m tests.interview_eval --contrast` passed with 10/10 and 0/10 respectively. Both are low confidence without a study reference. This case informed the fix. Intermediate scores and partial credit still need calibration on independent examples. The version test checks that replay keeps an earlier result and the next completed interview excludes that result from comparison.

The API suite checks anonymous access and disallowed origins, foreign source, session, status, answer, transition, feedback and practice IDs, invisible history and tasks, stale profile confirmation, index changes, trash, forged fields, simultaneous answer and task submissions, invalid ratings, instruction-like text and hidden guidance. It also checks failed evaluation, retry, stale run rejection, one result on final-answer replay, persistent answers and preserving scheduled plans. Model doubles replace inference only in deterministic tests. Live browser and performance runs use installed Qwen and MiniLM.

### Interview performance

The [live harness](../backend/tests/interview_eval.py) starts a new process with a disposable database, one synthetic owner, one approved Docker note and five mixed beginner answers for a backend developer. MiniLM indexes the note before measurement. Qwen starts cold. The counter measures async SQLAlchemy statements. Admission runs from TestClient submission to entry into the background task, including session validation. Graph time is separate, since TestClient waits for background completion. Each intermediate answer measures a full POST, excluding the next GET. History has one row. Times are milliseconds followed by SQL counts.

| Operation | Baseline ms / SQL | Repeat ms / SQL | Final coach-v2 ms / SQL |
| --- | ---: | ---: | ---: |
| Session admission | 155.2 / 8 | 501.1 / 8 | 2209.5 / 8 |
| Retrieval, question planning and publication | 13447.8 / 5 | 42848.2 / 5 | 31731.8 / 5 |
| First four answer submissions | 59.9, 30.6, 26.2, 30.8 / 6 each | 153.4, 50.8, 67.7, 47.3 / 7 each | 79.5, 44.9, 42.1, 41.4 / 7 each |
| Last answer and evaluation admission | 30.7 / 6 | 73.9 / 8 | 63.3 / 8 |
| Evaluation and result publication | 141559.5 / 10 | 194568.5 / 10 | 167337.0 / 10 |
| History | 290.3 / 3 | 42.4 / 3 | 62.1 / 3 |
| Feedback | 762.4 / 8 | 248.8 / 8 | 190.4 / 8 |

The final coach-v2 workload completed with six Qwen calls and 2460 total tokens. It overlapped other local checks, including the previous-phase browser suite. Each timing includes host scheduling delays. Neither the admission nor graph measurement represents browser time to first question.

The repeat used six Qwen calls and 2416 tokens. Both runs completed all five reviews and resolved the owned note for every answer. Neither run measured factual accuracy. The baseline overlapped some test work. The repeat overlapped backend tests and part of the Chrome workload on the same CPU. Planning and evaluation took longer on the repeat. The SQL counts added one profile lock per answer and one final admission check. History and feedback statement counts stayed constant. No causal timing conclusion follows.

The baseline used six Qwen calls and 2405 total tokens. The graph uses one planning call, batches distinct retrieval topics, skips embedding without eligible notes and reuses references for grading. There are no model calls between questions. History omits the plan, answers and result. Feedback uses bulk transcript and citation reads. The extra owner lock protects admission, and a final submission checks capacity before advancing. Timing is sensitive to machine load. These single sessions do not estimate typical latency or a speedup.

**Limitations.** Feedback can be wrong. The small local model selects question angles and interprets answers, while bounded question wording and examples restrict variety. Approved notes can contain errors. Validation checks structure, scope and known unsafe patterns. It cannot guarantee semantic correctness or resistance to every instruction attack. Unassessable answers receive zero with low confidence. The 70-point topic threshold and rubric need wider calibration. Comparison requires matching settings and uses the most recent qualifying result. Accepted practice is separate from scheduled work. The worker runs in process. An interrupted run needs expiry and retry, and native calls can outlive a timeout. Sustained throughput, long histories, peak memory, real student outcomes, other browsers, Docker Compose, remote CI, staging and production remain unverified. Voice, video and Phase 9 remain outside this work.

## Phase 7 results

**28 December 2026 · Windows x64, Python 3.12, PostgreSQL 17 with pgvector, Next.js 16.5.3 and local CPU inference.** See the [test design](testing-strategy.md#phase-7-tailoring-tests), [changed paths](requirements-traceability.md#phase-7-files), [score matrix](requirements-traceability.md#quiz-matrix) and [commands](../README.md#verification-and-migrations). The working tree included a partial P7 implementation. All results here are from this review using synthetic documents.

### Local checks

| Check | Observed result |
| --- | --- |
| Backend | `python -m pytest -q --tb=short --durations=5` passed 120/120 in 186.68 s. This includes 98 earlier-phase cases and 22 P7 cases. After adding direct checks on stored answers and grants, source trash and recovery, and question correctness, `python -m pytest -q tests/test_tailor.py --tb=short` passed 22/22 in 60.14 s. |
| Schema | `alembic current` already reported `0007_tailor` on the development database. `alembic check` found no drift. The disposable loopback PostgreSQL fixture upgraded to head, checked drift, downgraded to 0001 and upgraded again. |
| Quality | Ruff lint and format passed on 86 Python files. Mypy passed on 38 configured source files. Pip check found no broken requirements. ESLint, production build with TypeScript and standalone `tsc --noEmit` passed. |
| Browser | 16/16 passed in Chrome. `npm.cmd test` passed 3/3 health cases in 29.8 s. `python -m tests.browser` passed 8/8 account and resume cases in 1.0 min. `python -m tests.browser --jobs` passed 5/5 live jobs, learning and tailoring cases in 2.4 min. The P7 journey took 1.2 min. |
| Visual inspection | Reviewed the desktop preview, 375 px quiz and a Poppler rendering of a one-page synthetic 32-field export. Both export formats passed text round trips. No native Word layout check. |
| Earlier live evaluations | `python -m tests.job_eval` returned 24/24 fields, 7/7 classifications, 5/5 citations and 7/7 advice templates. `python -m tests.learning_eval` passed with two weeks, four tasks, 70 minutes, two citations and 25% after completion. `python -m tests.rag_eval` grounded 6/6 and abstained on 3/3 unsupported cases. The `--holdout` run grounded 2/3 and abstained on 2/2 unsupported cases. The known PostgreSQL paraphrase miss remains. These results match the earlier fixtures. |
| Documentation | Checked 219 local Markdown links, all 41 inventory paths against Git status, F01–F27, S01–S07, AC-01–AC-18, all six score rows and `git diff --check`. |

### Factuality and security

Three new tests initially reproduced publication after a lost index, publication with a modified source inconsistent with the saved facts, and an uncaught private grading schema error. The repository now compares reviewed facts before inference, locks the indexed revision at publication and returns a safe 503 on malformed grading data. Those cases and the two-call transient failure budget passed on rerun. Forced validation, PDF, DOCX, storage and transaction failures did not expose unvalidated content or create grants. Fields, dates, metrics, skills, record keys, achievements and role or qualification substitutions were checked against the reviewed catalog. Other resumes and subsequent profile changes did not supply facts.

The backend tested all six scores independently on fresh versions, both formats before and after each submission, duplicate and unrelated answers, fake scores and flags, guessing paths, wrong origins, foreign and anonymous requests, missing and modified objects, replay, immutability and version isolation. Four concurrent passes produced four attempts and one grant. A subsequent failure retained that grant. At 30 accepted attempts within a minute another new request returned 429. The API enforces the rolling window without a lifetime limit. The public quiz projection contained only questions, choices and their IDs. A text scan found no private key field names or writer instruction marker in frontend application code or the generated static and server bundles.

The initial lint check caught an internal anchor on the unavailable version screen. Switched to Next.js Link and reran lint and build. The first live browser run passed the tailoring journey but a previous matching test submitted during cold indexing. The test now retries the saved job only on a genuine `index_pending` response. The quiz journey derives selections from visible preview and match text, checks native required inputs, fails at 3/5, passes at 4/5, downloads both files, revisits attempt history and verifies fresh locks after regeneration and editing.

### Tailoring performance

Ran `python -m tests.tailor_eval` before and after the review. One uploaded PDF, four reviewed fields, four findings, local MiniLM-L6-v2 and Qwen2.5 1.5B Q4_K_M warmed by setup. Each run used one constrained writing call, no new embedding or matching calls, and 27 completion tokens. The prompt grew from 130 to 154 tokens to supply linked JD criteria. The generation measurement includes TestClient waiting for the graph and private exports. It is not the HTTP 202 acknowledgement time.

| Operation | Initial ms / SQL | Repeat ms / SQL | Repeat after build ms / SQL |
| --- | ---: | ---: | ---: |
| Generate and publish | 3574.90 / 21 | 10543.60 / 21 | 8962.22 / 21 |
| Preview | 27.28 / 4 | 47.42 / 4 | 41.39 / 4 |
| Quiz | 15.71 / 4 | 32.23 / 4 | 25.06 / 4 |
| Submit 4/5 | 31.84 / 9 | 62.34 / 9 | 53.59 / 9 |
| PDF | 18.62 / 4 | 38.24 / 4 | 31.53 / 4 |
| DOCX | 15.58 / 4 | 35.47 / 4 | 28.50 / 4 |

Both repeats were slower, including operations without model calls. The first repeat overlapped frontend tooling. The last ran after browser and build work finished. SQL counts did not change. These measurements cannot isolate the effect of prompt size or establish a typical latency. List queries omit heavy JSON, citations are checked in bulk, polling is bounded, and file rendering runs outside the event loop. Performance under sustained concurrency, large histories, maximum documents and peak memory are unmeasured.

**Limits.** One extractive template preserves reviewed wording. The validator measures fidelity to the evidence, not the truth of a student's own statements. Insufficient support, too few distinct quiz choices or unsupported characters can prevent publication. Historical files depend on the private store. A crash during handoff can leave orphaned files. Native calls may finish after timeout. Production retention, backups, crash recovery, rate limits across workers, row-level security, wider model and quiz evaluation, non-Chrome browsers, Docker Compose, remote CI and deployment remain unverified.

## Phase 6 results

**26 December 2026 · Windows x64, Python 3.12, PostgreSQL 17 with pgvector, local CPU models and Chrome.** See the [method](testing-strategy.md#phase-6-learning-tests), [file inventory](requirements-traceability.md#phase-6-files), [startup](../README.md#start-the-application) and [verification commands](../README.md#verification-and-migrations). Results apply to the local synthetic workloads only.

### Regression baseline and final checks

The initial checkout included partial learning backend work and an unapplied 0006 migration. The first startup failed under the Windows sandbox and the database was unavailable. After starting the repository cluster the pre-edit backend run passed 74/76. Both timed-out PDF cases passed in isolation. The initial account run passed 7/8 and the health run passed all three assertions with a worker teardown error. The two existing job journeys passed. The health and account reruns passed 3/3 and 8/8. An overlapping browser run found occupied ports. A later Chrome invocation reported ERR_NETWORK_IO_SUSPENDED. The final browser runs below used sequential suites with unchanged time limits.

| Final verification | Result |
| --- | --- |
| Backend | 98/98 passed in 105.05 s, including all 76 earlier tests and 22 learning cases. After adding a hostile indexed passage to the resource check, 22/22 learning tests passed again in 29.96 s. |
| Chrome | 15/15 passed. Live jobs and learning 4/4 in 1.1 min. Accounts and resumes 8/8 in 1.1 min. Health 3/3 in 23.7 s. |
| Database | Disposable databases passed upgrade to 0006, drift check, downgrade to 0001 and re-upgrade. The local development database was upgraded from 0005 to `0006_learning` with no drift. |
| Quality | Ruff lint and format passed on 76 files. Mypy passed on 30 configured application files. Pip check, ESLint, production build with TypeScript and standalone TypeScript no-emit passed. |
| Live regressions | Job Matcher 24/24 fields, 7/7 classifications, 5/5 citations, 7/7 advice templates. RAG calibration 6/6 grounded, 3/3 abstentions. Additional queries 2/3 grounded, 2/2 abstentions. The earlier PostgreSQL paraphrase miss persists. |

### Security and behavior

The [API and service tests](../backend/tests/test_learning.py) use real sessions and migrated PostgreSQL. They check all four labels, explicit missing confirmation, skip and self-report, unchanged history, priority and prerequisite rules, cyclic dependencies, 48 topics, a 180-day schedule, invalid budgets, duplicate titles, unsupported model keys, malformed JSON, failed generation, replay, stale answers and rollback. A duplicate model key originally raised the JD parser’s review exception. The planner now maps it to its own invalid output path before publication.

Anonymous access, foreign reports, plans, tasks, regeneration parents and note isolation, origin denial, unknown IDs, forged progress, priority, status and user IDs, and embedded instructions were exercised. Two competing completion writes at the same revision produced one 200 and one 409. A forced approval commit failure left the original draft unchanged. Added, reordered and dismissed tasks, active rescheduling, empty plans, reopening, archival and trash isolation passed. The browser persisted 1/3 completed (33%) over refresh and navigation, then reopened the task. Inspected the desktop draft and 375 px progress captures.

### Planner evaluation and performance

[Workload](../backend/tests/learning_eval.py) uses one matched synthetic resume and JD with four findings, a Docker partial gap, explicit Rust clarification and one approved Docker note. Each run uses a fresh process, with providers warmed by setup. The two-week, 60-minute daily budget yielded four tasks totaling 70 minutes in both runs. Both Docker tasks cited the owned note. Neither Rust task had a verified reference. One completion produced 25%. Each run made one local Qwen call using 152 prompt and 12 completion tokens. These checks cover structure, source selection and progress. They do not measure real skill acquisition or model accuracy across roles.

| Wall time and SQL statements | Initial | Repeat |
| --- | ---: | ---: |
| Gap report | 65.24 ms / 8 | 47.78 ms / 8 |
| Planner choices | 9508.78 ms | 5278.89 ms |
| Total generation including TestClient and background graph | 9697.09 ms / 25 | 5437.40 ms / 22 |
| Plan detail | 55.96 ms / 6 | 36.18 ms / 6 |
| Complete one task | 46.47 ms / 8 | 50.19 ms / 8 |

The initial graph reread a verified immutable report. The repeat passes only eligible topics from the queue transaction and checks visibility and the answer revision before saving. This removes three SQL statements on the fixture. One execution per version with varying machine load does not establish a latency improvement. No resume reparsing, new JD extraction or model calls for edits. Reads use bounded task sets, paged metadata and bulk citation lookup. Status polling stops on navigation, terminal state, request failure or the attempt cap.

**Limits.** The Phase 5 review and retrieval limitations below still apply. No separate improvements backlog file was found. No change to the matching engine, evidence policy or extraction workflow. Practice activities use bounded templates and a small prerequisite map. A sparse plan can use much less time than the available maximum. Study sources are explicitly approved private notes only. Source membership cannot certify educational quality. Dates use UTC. Local background tasks do not survive a process exit. Full completion event history after reopening, permanent erasure, retained-note downgrade, sustained concurrency, large private libraries, peak memory, model quality on real personal data, non-Chrome browsers, deployment, Docker Compose and remote CI were not verified. At the Phase 6 milestone P7 had not started.

## Phase 5 results

**25 December 2026 · Windows x64 · PostgreSQL 17 with pgvector · Python 3.12 · Chrome.** Pre-change checks passed 46 backend tests in 62.45 s, 3 health browser tests in 32.6 s and 8 account and resume tests in 59.2 s. These counts are separate from the following verification.

| Final check | Evidence |
| --- | --- |
| Backend | 76/76 passed in 405.15 s (46 prior, 30 Phase 5). After the final mixed-priority and responsibility normalization changes, all 30 matching tests passed again in 115.99 s. |
| Browser | Health 3/3 in 43.9 s. Isolated account and resume 8/8 in 2.2 minutes. Live Job Matcher 2/2 in 1.5 minutes, including the intended needs-review branch and a successful retry. Inspected desktop and 375 px report captures. |
| Migration | Revision `0005_jobs` at development head with no drift. Disposable PostgreSQL passed upgrade, Alembic check, downgrade to 0001 and re-upgrade. |
| Quality | Ruff lint and format passed for 65 Python files. ESLint, production build, standalone TypeScript no-emit and pip check passed. Mypy passed on 22 application modules. |
| Unrun | Docker Compose, remote GitHub Actions, staging, production and later product phases. |

See [exact commands](../README.md#verification-and-migrations), [additional commands](../README.md#job-matcher) and the [file inventory](requirements-traceability.md#phase-5-files).

### Security and regressions

The [Phase 5 tests](../backend/tests/test_jobs.py) cover anonymous create, PDF import and analysis, owner and foreign JD and report IDs, mutation and deletion, forged resume pairs, draft and trashed versions, document scope, stale profile and JD revisions, invalid URL, injected fields, origin checks, malformed or injected JD content and injected resume text. They exercise duplicate submissions, expiry, provider failure, failed final commit, changed citation text, review and confirmed-gap history. Test doubles only replace provider boundaries. The Phase 4 local evaluation also ran again. Its calibration Precision@2, Recall@2 and MRR were 0.500, 1.000 and 1.000. Additional questions yielded 0.333, 0.667 and 0.667 with two grounded answers out of three and two correct abstentions. The PostgreSQL paraphrase still missed.

Initial checks caught an autogenerated migration type and constraint ordering issue, lint and graph typing problems, two incorrectly escaped multiline fixtures, a Next.js route announcer matching the form alert and a test interacting before upload hydration. Fixed those causes. Running the suites simultaneously also produced timeouts in the existing invalid-login and restore-version tests. Both passed on the isolated rerun without changing their limits or assertions. Run suites sequentially on this machine.

### Live matching evaluation

[Method](testing-strategy.md#phase-5-matching-tests) · [workload](../backend/tests/job_eval.py). One synthetic three-page PDF with six answerable queries, one absent skill and seven requirements overall. Local Qwen2.5 1.5B Instruct Q4_K_M, MiniLM-L6-v2 at 384 dimensions, cosine floor 0.38 and top-k 2. Explicit headings constrain most of this example. This is an integration fixture and gives no population accuracy estimate.

Both executions produced 24/24 exact fields, 7/7 expected classifications, 5/5 valid displayed PDF citations and 7/7 expected recommendation templates. All six answerable requirements retrieved the expected page and fact at rank 1. Fixed-slot Precision@2 was 0.500, Recall@2 was 1.000 and MRR was 1.000. A reviewed fact can be shown without a page citation when the retrieved chunk does not pass every check. One Qwen call used 186 prompt and 56 completion tokens per execution. Confirmed missing is tested through the separate student action in the API and browser suites.

A separate exploratory prompt correctly separated a backend responsibility from required Python and preferred Docker. A mixed sentence about needing three years of Python and ideally Go initially became a single required item. The explicit mixed-priority check now routes this wording to review. The regression reuses the observed example. Complex prose, alternatives, negation, ambiguous titles, uncommon aliases, durations and qualifications still need human review. Repeated templates and evidence snippets cannot establish real competence.

### Performance review

Review of the first end-to-end path showed a second facts read during final validation. Loading that column on the locked row removes the extra read. Both measurements use the same local fixture and SQL instrumentation, with one fresh process per run. Qwen starts cold and MiniLM has already indexed the PDF. Timings are milliseconds. Machine load varied between executions.

| Measurement | Initial | Repeat |
| --- | ---: | ---: |
| Extraction | 10942.36 | 14037.29 |
| Embedding | 24.41 | 23.28 |
| Retrieval excluding embedding | 34.49 | 33.05 |
| Classification | 3.77 | 6.10 |
| Total including API and workflow | 11140.06 | 14291.53 |
| SQL statements | 20 | 20 |

The repeat also includes a student row lock to bound concurrent analysis. The SQL total includes status writes. No latency improvement is inferred. One constrained model call handles all spans. Batches reuse distinct queries and the exact index. Lists exclude report JSON, version selection loads metadata on demand, and status polling stops on completion or navigation. Unmeasured areas include large reports, peak memory, cold-start distributions, high concurrency, long histories and unattended process recovery. Native inference can outlive a timeout. Snapshot retention and lack of a durable queue are development limitations.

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
