# Requirements traceability

[Source specification v1.0](CareerPilot_AI_Source_of_Truth_Specification.pdf) · 24 December 2026 · [Architecture](architecture.md) · [Roadmap](implementation-roadmap.md) · [Decisions](decisions.md)

**Phase 10 release review · 1 January 2027.** P11 covers PDF §§13–17 and 20. See [this run](test-results.md#phase-10-results), [D41–D44](decisions.md) and [the deployment runbook](deployment.md). AC-01–AC-18 have local regression evidence across the backend, Chrome and the live API journey. The acceptance index retains the feature-specific historic records. Staging and production acceptance are open.

**Phase 9 local implementation.** See [tracker and chat verification](test-results.md#phase-9-results). See [interview evidence](test-results.md#phase-8-results) and [D35–D37](decisions.md). See [tailoring evidence](test-results.md#phase-7-results) and [D32–D34](decisions.md). See [learning evidence](test-results.md#phase-6-results) and [D29–D31](decisions.md). See [Phase 5 checks](test-results.md#phase-5-results) and [decisions D26–D28](decisions.md). F08 and F09 have been exercised with confirmed resume versions, live local models and PostgreSQL. Private study text is supported. Shared sources remain deferred. Read the [measured results](test-results.md#phase-4-results) before relying on retrieval quality. F01, F02, F05 and F06 passed locally. F03 and F04 cover their requested subsets. F07 uses reversible trash pending permanent retention. Docker Compose and remote GitHub Actions remain untested.

Section numbers refer to the PDF. P1–P11 identify implementation tasks. “Core” means the PDF requires the behavior. “Pack” identifies specific additions or clarifications from the prompt pack. “Baseline” identifies a proposed default. “Open” flags a policy or scope decision. Preserve these distinctions when updating status.

## Product coverage

| ID | Source | Scope | Required behavior and verification | Status |
| --- | --- | --- | --- | --- |
| F01 | §§5, 16–17 · P1 | Pack | Organize frontend and backend, typed validation, environment examples, PostgreSQL connection, migrations, development scripts, Git ignores, README, Docker Compose, lint and CI. Start both apps, verify landing page, API health from UI and real DB connectivity. | Verified locally · Compose configuration checked · container and CI execution unverified |
| F02 | §§3–4, 6.1 · P2 | Core | Register, sign in, persist and validate sessions, protect routes, sign out. Route first login to onboarding and returning users to the dashboard. Reject invalid sessions and cross-user access. | Verified locally · FastAPI Users |
| F03 | §§4, 6.1, 16 · P2 | Core + Pack | Maintain profile and preferences with name, email, education, degree, branch, graduation year, skills, projects, experience level and history, career goals, interests, roles and locations. Avoid repeated onboarding fields. Verify edits and reproducible report snapshots. | Phase 2 fields verified · matching snapshots supported for confirmed skills and education · broader fields pending |
| F04 | §§3–4 · P2 | Core | Dashboard shows profile, resumes, application progress, deadlines, learning and recent activity. Navigate to every module and settings. Include account, privacy and data controls, with provider settings where supported. Label unfinished modules. | Initial dashboard and Resume Library link verified · Job Matcher available · learning links available · Resume Tailor and Interview Coach available · application progress, deadline counts and chat navigation added · broader activity and settings pending |
| F05 | §§4, 6.2, 13 · P3 | Core | Accept private PDF resumes with type, signature, size and parsing checks. List only owned sources and versions with names, dates and processing states. View and select among originals. Test malformed, unsupported and oversized input. | Verified locally · owner-only uploads, listing, preview and version history |
| F06 | §§6.2, 14.1 · P3 | Core | Preserve original, extracted text, page metadata and structured contact, education, skills, projects, experience, certifications and achievements. Link evidence, review, correct and confirm fields. Test scans, failures, manual entry and retrieval after saving. | Verified locally · deterministic baseline and explicit review, no OCR or live AI |
| F07 | §§9.2, 13 · P3 | Pack + D18 | Replace or delete a source. Retain sources until a permanent policy is approved. Verify effects on private objects, parsed data, chunks, embeddings, evidence, generated artifacts and linked records. | Source and version trash hides retained evidence, restoration tested · permanent erasure pending |
| F08 | §§7–8 · P3–P4 | Core | Share one ingestion pipeline for resumes, JDs, interview material, learning and approved career documents. Normalize safely, overlap chunks, preserve metadata, embed and persist vectors with readiness and owner. Verify re-embedding after a model change. | Verified for resume originals, explicit resume re-indexing and private study text · integrations for future source types pending |
| F09 | §§8, 13 · P4 | Core | Apply document access and metadata filters before semantic ranking. Build grounded context with valid source IDs, page and section. Test relevance, irrelevant results, missing evidence, incorrect citations, embedded instructions and cross-user isolation. | Local exact search, pre-ranking isolation, relevance, context and citations tested · quality limits recorded |
| F10 | §§4, 6.3 · P5 | Core | Paste and save a JD with optional company, role, location and URL. Extract title, summary, responsibilities, required and preferred skills, technical criteria, experience, education and keywords. Show incomplete fields for correction. JD file upload is optional. | Local JD CRUD, revision history, reviewed PDF import and constrained extraction · complex descriptions may require editing |
| F11 | §§6.3, 14, 19 · P5 | Core + D26 | Compare the selected resume and profile against every requirement. Preserve matched, partial, missing and unverified with evidence or reasons. Show relevant projects, experience, qualifications, gaps and next actions. Save input revisions. No inference of inability from absence. See D05. | Local exact-version matching and explicit gap confirmation · see D26–D28 |
| F12 | §§0, 6.3 · P5 | Pack | If a percentage is used, publish and test its calculation. Explain limitations. No ATS, shortlisting or hiring guarantees. | Counts only · no score or probability |
| F13 | §§6.4, 7 · P6 | Core | Rank demonstrated, partial and outstanding requirements using importance, prerequisites and stated availability. Build a time-bounded roadmap with weekly milestones, daily or scheduled tasks, topics, objectives, resources, effort, exercises, suggested projects and completion criteria. | Verified locally · bounded Qwen activities and approved private notes · D29–D31 |
| F14 | §§4, 6.4 · P6 | Core + Pack | Let the student accept, edit, reorder or dismiss tasks before saving. Update due dates, status, completion time and progress. Regenerate only with approval. Verify persistence and user isolation. | Verified locally · versioned drafts, progress and isolation |
| F15 | §§6.5, 7, 11 · P7 | Core + Pack | Run the LangGraph tailoring workflow from one existing source, analyzed JD and reviewed profile. Reorder relevant projects and skills, improve clarity and use accurate JD wording in ATS-friendly output. | Verified locally · LangGraph with the existing match, source and local writer |
| F16 | §§8, 11, 14 · P7 | Core | Map every claim to supported facts or approved corrections. Detect added skills, stacks, false roles, employers, internships, projects, achievements, metrics, dates, degrees and certifications. Block preview until removed or corrected and revalidated. Show unsupported requirements as gaps. | Verified locally · Reviewed fields and references only · synthetic mutation tests |
| F17 | §§6.5, 9, 11 · P7 | Core | Persist immutable version ID and number, source and JD IDs, profile snapshot, structured content, hash, evidence, validation report, generation time, private export references and unlock state. Editing or regeneration starts a new locked version and quiz. | Verified locally · Immutable numbered versions and locked edits |
| F18 | §§4, 11 · P7 | Core | Show read-only preview, evidence, changes and lock reason after validation. Disable export while locked and explain copying limitations. No direct file link. Confirm direct API denial. | Verified locally · Protected evidence and preview · direct denial tested |
| F19 | §§6.6, 12 · P7 | Core + Pack | One active quiz per version, exactly five questions grounded in projects, technologies, changes and claim ownership, JD fit and gaps. Validate clear answer keys. Use single-answer MCQs. Keep answers private before submission. | Verified locally · Five version-specific MCQs · private grading data |
| F20 | §§9, 12–13 · P7 | Core + Pack | Server validates five answers, grades privately, rate-limits and records attempts with revision, answers, score, result and time. Return explanations. Permit unlimited retakes. Verify the full matrix below. | Verified locally · All six scores, replay, retakes and concurrent passes |
| F21 | §§6.6, 11–13 · P7 | Core | Check session, owner, exact version, matching pass, idempotent unlock, format and private file existence before PDF or DOCX delivery. Reject foreign or stale grants, forged state and guessed URLs. | Verified locally · Both formats, matching pass and grant, foreign IDs and missing files |
| F22 | §§4, 6.7 · P8 | Core + Pack | Choose role, JD, difficulty, focus and technical, HR, mixed or project-based practice. Use profile, resume and approved RAG resources. Save session, question plan and one answer at a time. Verify a complete text session. | Verified locally · all modes and levels with deterministic adapters, mixed live API and technical Chrome journey |
| F23 | §§6.7, 7 · P8 | Core + Pack | Apply a stated rubric for correctness, completeness, clarity, relevance, structure and reasoning. Show strengths, omissions, improved answer, uncertainty and follow-up practice. Review progress across attempts and convert weaknesses into learning tasks. Avoid hiring judgments. | Verified locally · coach-v2, retry, comparison and opt-in exercises · broader calibration pending |
| F24 | §§4, 6.8 · P9 | Core + Pack | Create, read, update and delete own applications with company, role, optional JD, applied date, deadline, status, rounds, notes, next action and related version. Verify timestamped event history, list, dashboard, progress and company, role, status and date filters. | Implemented locally · [Phase 9 checks and limits](test-results.md#phase-9-results) |
| F25 | §§6.8, 7 · P9 | Core + Pack | Cover Interested, Preparing, Applied, Online assessment, Interview, Offer and Rejected as example stages. Application Agent summarizes progress, prioritizes deadlines and suggests preparation or follow-ups. Student controls updates. No automatic contact or applications. | Implemented locally · [Phase 9 checks and limits](test-results.md#phase-9-results) |
| F26 | §§2, 6.9, 15, 20 · P10 | Pack | Career Assistant uses authorized profile, resumes, JDs, matches, gaps, plans, interview resources, application history and supplied career documents. Explain feedback, organize study, practise questions and summarize applications. Show scope, citations and clarification when evidence conflicts or is absent. | Implemented locally · [Phase 9 checks and limits](test-results.md#phase-9-results) |
| F27 | §§6.9, 7, 13 · P10 | Pack | Keep secure, inspectable user-scoped conversation history. Limit tool calls to approved operations. Confirm important mutations. Test foreign conversations, unauthorized actions and unsupported company or vacancy claims. | Implemented locally · [Phase 9 checks and limits](test-results.md#phase-9-results) |

## Shared requirements

| ID | Source | Verification target | Status |
| --- | --- | --- | --- |
| S01 | §§3–4, 14 · P2–P11 | Professional, consistent desktop and mobile layouts, semantic forms, keyboard navigation, contrast, labels, owner-filtered lists and details, loading, empty, success, error and progress states. | Partial · skip link, input contrast and dashboard regression added · desktop and mobile account, library, Job Matcher, learning, tailoring and interview flows |
| S02 | §§5, 9–10 · P1–P11 | Modular boundaries, validated requests and responses, type hints, migration-managed schema, owner-safe relationships, pagination, safe errors, idempotent retryable operations and 202 with status for long work. | Partial · request limits and safe errors added · owner-scoped interviews, tailoring, learning and JD history, 202 run status, validation, retries and migrations |
| S03 | §§7, 13–14 · P3–P11 | Narrow agent tools and schemas, minimal state, authorized recovery, observable run IDs, sanitized failures, bounded retries, timeouts, rate and cost limits. Verify no duplicate versions on retry. | Partial · readiness, request IDs and single-process limits added · bounded P5, P6, P7 and P8 graphs with run IDs, expiry and safe failures · Phase 9 chat state, interruption recovery and synchronous review receipts added |
| S04 | §§8, 9, 13 · P2–P11 | Authenticate every protected route. Scope parent and child records, vectors, files and jobs. Review database permissions and row-level security where supported. Deny foreign IDs without existence disclosure. | Partial · API route inventory and runtime grants added · JD, report, version, document, plan, task, tailored version, quiz, grant, interview, practice, application, event, conversation, message, run and session isolation tested · RLS and future resources pending |
| S05 | §§13–14, 17 · P1–P11 | Private buckets, no permanent public URLs, server secrets, no sensitive logs or prompts, minimal personal context, deletion flow, injection resistance and explicit approval for external effects. Check client bundles and logs. | Partial · annotation policy, minimal worker environment and redacted requests added · local-only inference, injection cases, private storage, no-store and trash tested |
| S06 | §§14–17 · P11 | Evaluate extraction, retrieval, factual support, quiz correctness and interview quality on test data. Run unit, API, integration, security, regression and end-to-end suites. Record actual results and remaining risks. | [210 backend tests and 18 Chrome cases](test-results.md#phase-10-results) · synthetic local evidence only |
| S07 | §§16–17, 20 · P11 | Verify reproducible Docker setup, blank env examples, staging migrations, HTTPS, web/API/worker deployment, private storage, health, monitoring, backups, recovery, README and deployment instructions before release. | [Native migration round trip, paired backup and restore](test-results.md#phase-10-results) · [Compose syntax checked](deployment.md) · container and HTTPS execution pending |

## Phase 9 verification

The Phase 9 request dated 30 December 2026 covers both P9 and P10, F24–F27, dashboard F04, retrieval F08–F09 and S01–S06. See [D38–D40](decisions.md), [the API and retrieval contract](architecture.md#applications-and-career-assistant), [strategy](testing-strategy.md#phase-9-tracker-and-chat-tests) and [results](test-results.md#phase-9-results). Update PDF §§6.8–6.9, 9–10 and 18.1 at revision. The specification, quiz gate and production scope have not changed.

## Phase 9 files

The initial Git working tree was clean. These are the 39 source, test and documentation paths in the Phase 9 change.

```text
README.md
backend/app/agents/career.py
backend/app/api/routes/applications.py
backend/app/api/routes/career.py
backend/app/main.py
backend/app/models/__init__.py
backend/app/repositories/applications.py
backend/app/repositories/career.py
backend/app/repositories/career_sources.py
backend/app/schemas/applications.py
backend/app/schemas/career.py
backend/app/services/applications.py
backend/app/services/career.py
backend/migrations/versions/0009_career_workspace.py
backend/mypy.ini
backend/tests/browser.py
backend/tests/test_career.py
docs/architecture.md
docs/decisions.md
docs/implementation-roadmap.md
docs/requirements-traceability.md
docs/test-results.md
docs/testing-strategy.md
frontend/account-tests/accounts.spec.ts
frontend/account-tests/career.spec.ts
frontend/app/(student)/applications/[id]/page.tsx
frontend/app/(student)/applications/new/page.tsx
frontend/app/(student)/applications/page.tsx
frontend/app/(student)/career-assistant/page.tsx
frontend/app/(student)/dashboard/page.tsx
frontend/app/api/v1/[...path]/route.ts
frontend/components/applications/detail.tsx
frontend/components/applications/editor.tsx
frontend/components/applications/overview.tsx
frontend/components/applications/shared.tsx
frontend/components/career-assistant.tsx
frontend/components/student-nav.tsx
frontend/lib/applications.ts
frontend/playwright.accounts.config.ts
```

## Phase 8 verification

The user's text Interview Coach request covers F22–F23 and AC-15. It uses F02–F04, F08–F11 and F13–F14 and exercises S01–S06 and the interview portion of AC-18. See [D35–D37](decisions.md), [API and lifecycle](architecture.md#interview-coach), [method](testing-strategy.md#phase-8-interview-tests) and [execution record](test-results.md#phase-8-results). Update PDF §§6.7, 9–10 and 18.1 at revision to include profile-only and project practice, the configurable 5–10 range, per-mode rubric, comparisons and optional exercises. The source PDF and P7 quiz are unchanged.

## Phase 8 files

Relative to the Phase 7 commit. This checkout already contained the uncommitted interview module, migration, navigation, tests and draft documentation. The 29 December review extended the existing work.

New paths (22)

```text
backend/app/agents/interviews.py
backend/app/api/routes/interviews.py
backend/app/repositories/interview_practice.py
backend/app/repositories/interviews.py
backend/app/schemas/interviews.py
backend/app/services/interview_feedback.py
backend/app/services/interview_questions.py
backend/migrations/versions/0008_interviews_coach.py
backend/tests/interview_eval.py
backend/tests/test_interviews.py
frontend/account-tests/interviews.spec.ts
frontend/app/(student)/interviews/[id]/page.tsx
frontend/app/(student)/interviews/loading.tsx
frontend/app/(student)/interviews/new/page.tsx
frontend/app/(student)/interviews/not-found.tsx
frontend/app/(student)/interviews/page.tsx
frontend/app/(student)/learning/practice/page.tsx
frontend/components/interviews/practice.tsx
frontend/components/interviews/results.tsx
frontend/components/interviews/session.tsx
frontend/components/interviews/setup.tsx
frontend/lib/interviews.ts
```

Modified paths (21)

```text
AGENTS.md
README.md
backend/app/main.py
backend/app/models/__init__.py
backend/app/rag/local.py
backend/app/rag/providers.py
backend/mypy.ini
backend/tests/browser.py
docs/architecture.md
docs/decisions.md
docs/implementation-roadmap.md
docs/requirements-traceability.md
docs/test-results.md
docs/testing-strategy.md
frontend/account-tests/accounts.spec.ts
frontend/app/(student)/dashboard/page.tsx
frontend/app/(student)/learning/page.tsx
frontend/app/api/v1/[...path]/route.ts
frontend/components/student-nav.tsx
frontend/lib/student.ts
frontend/playwright.accounts.config.ts
```

## Phase 7 verification

The supplied Phase 7 request covers F15–F21 and AC-06 through AC-14. S01–S06 also apply. See the [contract](architecture.md#resume-tailor), [tests](testing-strategy.md#phase-7-tailoring-tests), [execution evidence](test-results.md#phase-7-results) and [D32–D34](decisions.md). Update PDF §§6.5–6.6, 9–13 and 18.1 in the next revision for version grouping, both download checks, single-answer questions and unlimited retakes. Retain the original five-question threshold. The PDF is unchanged.

## Phase 7 files

Relative to the Phase 6 commit. The checkout already contained uncommitted backend, migration, frontend, test, architecture, decision and contributor work. This review retained it and extended the evidence checks, failure handling, quiz generation, navigation, tests and documentation.

New paths (18)

```text
backend/app/agents/tailor.py
backend/app/api/routes/tailor.py
backend/app/repositories/tailor.py
backend/app/schemas/tailor.py
backend/app/services/exports.py
backend/app/services/quiz.py
backend/app/services/tailor.py
backend/migrations/versions/0007_tailor_tailor.py
backend/tests/tailor_eval.py
backend/tests/test_tailor.py
frontend/app/(student)/resume-tailor/[id]/page.tsx
frontend/app/(student)/resume-tailor/error.tsx
frontend/app/(student)/resume-tailor/loading.tsx
frontend/app/(student)/resume-tailor/not-found.tsx
frontend/app/(student)/resume-tailor/page.tsx
frontend/components/tailor/gate.tsx
frontend/components/tailor/generate.tsx
frontend/lib/tailor.ts
```

Modified paths (23)

```text
AGENTS.md
README.md
backend/app/core/identity.py
backend/app/main.py
backend/app/models/__init__.py
backend/app/services/pdf_worker.py
backend/app/services/resume_parser.py
backend/app/storage/resumes.py
backend/mypy.ini
backend/requirements.txt
docs/architecture.md
docs/decisions.md
docs/implementation-roadmap.md
docs/requirements-traceability.md
docs/test-results.md
docs/testing-strategy.md
frontend/account-tests/accounts.spec.ts
frontend/account-tests/jobs.spec.ts
frontend/app/(student)/dashboard/page.tsx
frontend/app/(student)/jobs/[jobId]/analysis/[matchId]/page.tsx
frontend/app/(student)/resumes/page.tsx
frontend/app/api/v1/[...path]/route.ts
frontend/components/student-nav.tsx
```

## Phase 6 verification

The user’s 26 December Phase 6 request implements F13–F14 and AC-05 in pack order. Keep the D26 evidence rules, new D29–D31 clarification and plan decisions and updated study scope for F08–F09. F04 and S01–S06 have partial product coverage. Revise PDF §§6.4, 8–10, 16 and 19 as recorded in [decisions](decisions.md). The source PDF is unchanged. See [API and lifecycle](architecture.md#learning-roadmap), [test methodology](testing-strategy.md#phase-6-learning-tests) and [results](test-results.md#phase-6-results). At the Phase 6 milestone P7 had not started.

## Phase 6 files

Relative to the Phase 5 Git commit. The checkout already contained partial work in the models, ingestion, mypy settings, migration 0006, study retrieval, learning repository and schema, gaps, planner and roadmap services. These were retained and extended or formatted.

New paths (20)

```text
backend/app/agents/learning.py
backend/app/api/routes/learning.py
backend/app/rag/study.py
backend/app/repositories/learning.py
backend/app/schemas/learning.py
backend/app/services/gaps.py
backend/app/services/planner.py
backend/app/services/roadmap.py
backend/migrations/versions/0006_learning_roadmap.py
backend/tests/learning_eval.py
backend/tests/test_learning.py
frontend/app/(student)/learning/error.tsx
frontend/app/(student)/learning/loading.tsx
frontend/app/(student)/learning/not-found.tsx
frontend/app/(student)/learning/page.tsx
frontend/app/(student)/learning/plans/[id]/page.tsx
frontend/app/(student)/learning/reports/[id]/page.tsx
frontend/components/learning/gaps.tsx
frontend/components/learning/plan.tsx
frontend/lib/learning.ts
```

Modified paths (19)

```text
README.md
backend/app/main.py
backend/app/models/__init__.py
backend/app/rag/ingest.py
backend/mypy.ini
docs/architecture.md
docs/decisions.md
docs/implementation-roadmap.md
docs/requirements-traceability.md
docs/test-results.md
docs/testing-strategy.md
frontend/account-tests/accounts.spec.ts
frontend/account-tests/jobs.spec.ts
frontend/app/(student)/dashboard/page.tsx
frontend/app/(student)/jobs/[jobId]/analysis/[matchId]/page.tsx
frontend/app/api/v1/[...path]/route.ts
frontend/components/student-nav.tsx
frontend/lib/jobs.ts
frontend/lib/server-api.ts
```

## Phase 5 verification

The user's 25 December Phase 5 request resolves D05 for F11. Update PDF §19 to reserve missing for established gaps. Unsupported stays unverified. F10–F12 use the job-specific [contract](architecture.md#job-matcher) under D26–D28. See [testing methodology](testing-strategy.md#phase-5-matching-tests) and [execution evidence](test-results.md#phase-5-results). The PDF remains unchanged. P6 was authorized separately on 26 December.

## Phase 5 files

Created 21 files.

```text
backend/app/agents/jobs.py
backend/app/api/routes/jobs.py
backend/app/repositories/jobs.py
backend/app/schemas/jobs.py
backend/app/services/jd.py
backend/app/services/matching.py
backend/migrations/versions/0005_jobs_jobs.py
backend/tests/job_eval.py
backend/tests/test_jobs.py
frontend/account-tests/jobs.spec.ts
frontend/app/(student)/jobs/[jobId]/analysis/[matchId]/page.tsx
frontend/app/(student)/jobs/[jobId]/page.tsx
frontend/app/(student)/jobs/error.tsx
frontend/app/(student)/jobs/loading.tsx
frontend/app/(student)/jobs/new/page.tsx
frontend/app/(student)/jobs/not-found.tsx
frontend/app/(student)/jobs/page.tsx
frontend/components/jobs/actions.tsx
frontend/components/jobs/editor.tsx
frontend/components/jobs/workspace.tsx
frontend/lib/jobs.ts
```

Modified 23 files.

```text
README.md
backend/app/main.py
backend/app/models/__init__.py
backend/app/rag/local.py
backend/app/rag/providers.py
backend/app/rag/retrieval.py
backend/app/services/resumes.py
backend/mypy.ini
backend/requirements.txt
backend/tests/browser.py
docs/architecture.md
docs/decisions.md
docs/implementation-roadmap.md
docs/requirements-traceability.md
docs/test-results.md
docs/testing-strategy.md
frontend/account-tests/accounts.spec.ts
frontend/app/(student)/dashboard/page.tsx
frontend/app/api/v1/[...path]/route.ts
frontend/components/student-nav.tsx
frontend/lib/resume-server.ts
frontend/lib/server-api.ts
frontend/playwright.accounts.config.ts
```

## Phase 4 verification

The Phase 4 request authorized pgvector. The user approved local MiniLM-L6-v2 and Qwen2.5 1.5B downloads. See D22–D25 in [decisions](decisions.md), [shared retrieval](architecture.md#shared-retrieval) and [test evidence](test-results.md#phase-4-results). At the Phase 4 milestone AC-17 and AC-18 were future acceptance cases. The underlying retrieval and ingestion checks do not certify those workflows.

## Phase 4 files

Created 18 files.

```text
backend/app/api/routes/rag.py
backend/app/rag/__init__.py
backend/app/rag/backfill.py
backend/app/rag/chunking.py
backend/app/rag/grounding.py
backend/app/rag/ingest.py
backend/app/rag/local.py
backend/app/rag/providers.py
backend/app/rag/retrieval.py
backend/app/rag/sources.py
backend/app/schemas/rag.py
backend/migrations/versions/0004_rag_documents.py
backend/mypy.ini
backend/requirements-local.txt
backend/tests/rag_eval.py
backend/tests/test_rag.py
scripts/download_models.py
scripts/install_pgvector.py
```

Modified 16 files.

```text
README.md
backend/.env.example
backend/app/api/routes/resumes.py
backend/app/core/config.py
backend/app/main.py
backend/app/models/__init__.py
backend/app/services/resumes.py
backend/requirements-dev.txt
backend/requirements.txt
docs/architecture.md
docs/decisions.md
docs/implementation-roadmap.md
docs/requirements-traceability.md
docs/test-results.md
docs/testing-strategy.md
infra/docker-compose.yml
```

Local state outside Git includes the two provider switches in `backend/.env`, Python packages in `backend/.venv`, the verified archive and Windows extension under `.local`, model artifacts in `.local/models`, migration 0004 in the development database and generated caches and test outputs. No frontend code, source specification, earlier migration or permanent rule changes.

## Phase 3 verification

AC-02 combines successful owner upload, original preview, parsed details and persisted edits with anonymous denial and cross-user tests. See the [test record](test-results.md#phase-3-results) and [API contract](architecture.md#private-resume-library). The user's Phase 3 clarification requires restorable private trash without automatic purge until retention is approved. Record D18 in the next specification revision. At the Phase 3 milestone F08 covered source text and metadata only.

## Phase 3 files

Created 24 files.

```text
backend/app/api/routes/resumes.py
backend/app/schemas/resume.py
backend/app/services/pdf_worker.py
backend/app/services/resume_files.py
backend/app/services/resume_parser.py
backend/app/services/resumes.py
backend/app/storage/__init__.py
backend/app/storage/resumes.py
backend/migrations/versions/0003_resume_library.py
backend/tests/sample_pdf.py
backend/tests/test_resumes.py
frontend/app/(student)/resumes/[resumeId]/page.tsx
frontend/app/(student)/resumes/[resumeId]/versions/[versionId]/page.tsx
frontend/app/(student)/resumes/error.tsx
frontend/app/(student)/resumes/loading.tsx
frontend/app/(student)/resumes/not-found.tsx
frontend/app/(student)/resumes/page.tsx
frontend/app/(student)/resumes/upload/page.tsx
frontend/components/resumes/editor.tsx
frontend/components/resumes/trash.tsx
frontend/components/resumes/upload.tsx
frontend/components/resumes/version.tsx
frontend/lib/resume-server.ts
frontend/lib/resumes.ts
```

Modified 18 files.

```text
README.md
backend/.env.example
backend/app/core/config.py
backend/app/main.py
backend/app/models/__init__.py
backend/requirements.txt
backend/tests/browser.py
docs/architecture.md
docs/decisions.md
docs/implementation-roadmap.md
docs/requirements-traceability.md
docs/test-results.md
docs/testing-strategy.md
frontend/account-tests/accounts.spec.ts
frontend/app/(student)/dashboard/page.tsx
frontend/app/api/v1/[...path]/route.ts
frontend/components/student-nav.tsx
frontend/lib/server-api.ts
```

## Phase 2 verification

The [account test record](test-results.md#phase-2-results) covers the migration, registration, session expiry, server-side logout, two-tab behavior, profile persistence, owner isolation, optional onboarding and dashboard. API paths and field rules are in [architecture](architecture.md#student-accounts-and-profiles).

## Phase 2 files

The implementation and test inventory follows. Updated documentation includes `README.md`, `docs/architecture.md`, `docs/decisions.md`, `docs/implementation-roadmap.md`, `docs/requirements-traceability.md`, `docs/testing-strategy.md` and `docs/test-results.md`.

```text
.github/workflows/foundation.yml
backend/.env.example
backend/app/core/config.py
backend/app/core/errors.py
backend/app/main.py
backend/app/models/__init__.py
backend/requirements.txt
frontend/.env.example
frontend/app/globals.css
frontend/app/page.tsx
frontend/package.json
backend/app/api/routes/auth.py
backend/app/api/routes/profile.py
backend/app/core/identity.py
backend/app/schemas/student.py
backend/app/services/__init__.py
backend/app/services/profiles.py
backend/migrations/versions/0002_student_accounts.py
backend/tests/__init__.py
backend/tests/browser.py
backend/tests/database.py
backend/tests/test_accounts.py
frontend/account-tests/accounts.spec.ts
frontend/app/(auth)/layout.tsx
frontend/app/(auth)/login/page.tsx
frontend/app/(auth)/register/page.tsx
frontend/app/(student)/dashboard/page.tsx
frontend/app/(student)/error.tsx
frontend/app/(student)/layout.tsx
frontend/app/(student)/profile/page.tsx
frontend/app/api/v1/[...path]/route.ts
frontend/components/auth-form.tsx
frontend/components/brand.tsx
frontend/components/completion.tsx
frontend/components/profile-form.tsx
frontend/components/student-nav.tsx
frontend/lib/server-api.ts
frontend/lib/student.ts
frontend/playwright.accounts.config.ts
```

## Phase 1 verification

On 24 December 2026, **12/12 backend tests and 3/3 browser tests passed** locally. F01 also passed the PostgreSQL outage and recovery check, Alembic verification, frontend production build, ESLint and Ruff checks. Docker Compose and remote GitHub Actions remain untested. These results cover the local foundation only. No product acceptance criterion had been executed at that stage.

See the [Phase 1 test record](test-results.md#phase-1-results), [performance review](test-results.md#performance-and-optimization-review), [testing strategy](testing-strategy.md) and [setup commands](../README.md).

## Phase 1 files

Changed documentation includes `README.md`, `docs/architecture.md`, `docs/decisions.md`, `docs/implementation-roadmap.md` and this report. The local generated configuration files `backend/.env` and `frontend/.env.local` remain ignored. New source and tooling files follow.

```text
.github/workflows/foundation.yml
.gitignore
backend/.env.example
backend/alembic.ini
backend/app/__init__.py
backend/app/api/__init__.py
backend/app/api/routes/__init__.py
backend/app/api/routes/health.py
backend/app/core/__init__.py
backend/app/core/config.py
backend/app/core/errors.py
backend/app/database/__init__.py
backend/app/database/connection.py
backend/app/main.py
backend/app/models/__init__.py
backend/app/schemas/__init__.py
backend/app/schemas/health.py
backend/migrations/env.py
backend/migrations/script.py.mako
backend/migrations/versions/0001_foundation.py
backend/requirements-dev.txt
backend/requirements.txt
backend/tests/test_foundation.py
frontend/.env.example
frontend/app/globals.css
frontend/app/icon.svg
frontend/app/layout.tsx
frontend/app/page.tsx
frontend/components/flight-scene.tsx
frontend/components/status-panel.tsx
frontend/eslint.config.mjs
frontend/lib/api.ts
frontend/next.config.ts
frontend/package-lock.json
frontend/package.json
frontend/playwright.config.ts
frontend/postcss.config.mjs
frontend/tests/health.spec.ts
frontend/tsconfig.json
infra/docker-compose.yml
scripts/local_postgres.py
scripts/setup_env.py
```

## Acceptance index

PDF §15.1 provides the identifiers. Link test names and run evidence here as they exist.

| ID | Requirement | Evidence needed | Test status |
| --- | --- | --- | --- |
| AC-01 | F02, S04 | Anonymous access denied for profile, resumes, JDs and applications. | Passed locally · anonymous profile, resume, JD and application reads denied |
| AC-02 | F05–F06 | Valid PDF parsed and visible only to owner. | Passed locally · synthetic text PDF, owner and foreign-user checks |
| AC-03 | F10 | Pasted JD yields responsibilities and required/preferred skills. | Passed locally on labeled fixtures · see extraction limits |
| AC-04 | F11 | Every requirement labeled with evidence or an explanation. | Passed locally on synthetic cases including partial and explicit confirmation |
| AC-05 | F13–F14 | Review a plan and persist task completion. | Passed locally · [API and live Chrome](test-results.md#phase-6-results) |
| AC-06 | F15, F17 | Tailored version uses selected resume and JD. | Passed locally · [P7 checks](test-results.md#phase-7-results) |
| AC-07 | F16 | Validator detects unsupported claims and prevents fabrication. | Passed locally · [P7 checks](test-results.md#phase-7-results) |
| AC-08 | F18, F21 | Preview accessible, export denied before pass. | Passed locally · [P7 checks](test-results.md#phase-7-results) |
| AC-09 | F19 | Active version quiz has exactly five questions. | Passed locally · [P7 checks](test-results.md#phase-7-results) |
| AC-10 | F20–F21 | 3/5 fails, no grant and direct request denied. | Passed locally · [P7 checks](test-results.md#phase-7-results) |
| AC-11 | F20–F21 | 4/5 passes and permits exact version download. | Passed locally · [P7 checks](test-results.md#phase-7-results) |
| AC-12 | F20–F21 | 5/5 passes and permits exact version download. | Passed locally · [P7 checks](test-results.md#phase-7-results) |
| AC-13 | F17, F21 | Passing A leaves regenerated B locked. | Passed locally · [P7 checks](test-results.md#phase-7-results) |
| AC-14 | F20–F21 | Client state or forged score/pass flag cannot grant access. | Passed locally · [P7 checks](test-results.md#phase-7-results) |
| AC-15 | F22–F23 | Answers persist and feedback follows rubric. | Passed locally · [saved answers, live rubric evaluation, retry and Chrome](test-results.md#phase-8-results) |
| AC-16 | F24–F25 | Owner creates, updates and views applications and events. | Passed locally · authenticated CRUD, history, stale updates and Chrome review |
| AC-17 | F26–F27 | Private retrieval scoped and used sources cited. | Passed locally · cross-user vector isolation, citation checks and live Chrome |
| AC-18 | S03 | Long workflows expose run ID, state and safe errors. | Passed locally · prior domain runs, chat polling, sanitized failures, expiry, retry and review receipts |

## Quiz matrix

Test each case independently with a previously locked version, authenticated owner and existing file. Verify the saved attempt, entitlement and a direct download request. Repeat for each supported export format.

| Correct | Server result | Unlock for this version | Direct download | Test status |
| --- | --- | --- | --- | --- |
| 0/5 | Fail | None | Denied | Passed · PDF and DOCX |
| 1/5 | Fail | None | Denied | Passed · PDF and DOCX |
| 2/5 | Fail | None | Denied | Passed · PDF and DOCX |
| 3/5 | Fail | None | Denied | Passed · PDF and DOCX |
| 4/5 | Pass | Granted | Allowed | Passed · PDF and DOCX |
| 5/5 | Pass | Granted | Allowed | Passed · PDF and DOCX |

Also exercise failed then passing retakes, repeat submissions, malformed answers, wrong quiz revision, foreign user, old attempt against a new version, edit and regeneration, missing object, unavailable quiz service and storage outage. No failure may create an entitlement.

## Updating the report

For each change, record implementation files, migration identifiers where relevant, test commands, results and residual gaps beside the affected IDs. Promote a feature to verified only when UI, API, persistence, authorization, failure handling and tests have been demonstrated. Track deferred capabilities separately in [decisions](decisions.md#deferred-scope).
