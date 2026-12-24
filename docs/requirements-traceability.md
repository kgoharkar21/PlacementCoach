# Requirements traceability

[Source specification v1.0](CareerPilot_AI_Source_of_Truth_Specification.pdf) · 24 December 2026 · [Architecture](architecture.md) · [Roadmap](implementation-roadmap.md) · [Decisions](decisions.md)

**Phase 2 local verification.** F01 and F02 passed locally. F03 and F04 cover the requested Phase 2 subset and have additional product requirements pending. F05–F27 remain unbuilt. [Phase 2 evidence](test-results.md#phase-2-results) covers the new implementation and Phase 1 regressions. Compose and remote GitHub Actions remain untested.

Section numbers refer to the PDF. P1–P11 identify implementation tasks. “Core” means the PDF requires the behavior. “Pack” identifies specific additions or clarifications from the prompt pack. “Baseline” identifies a proposed default. “Open” flags a policy or scope decision. Preserve these distinctions when updating status.

## Product coverage

| ID | Source | Scope | Required behavior and verification | Status |
| --- | --- | --- | --- | --- |
| F01 | §§5, 16–17 · P1 | Pack | Organize frontend and backend, typed validation, environment examples, PostgreSQL connection, migrations, development scripts, Git ignores, README, Docker Compose, lint and CI. Start both apps, verify landing page, API health from UI and real DB connectivity. | Verified locally · Compose and CI unrun |
| F02 | §§3–4, 6.1 · P2 | Core | Register, sign in, persist and validate sessions, protect routes, sign out. Route first login to onboarding and returning users to the dashboard. Reject invalid sessions and cross-user access. | Verified locally · FastAPI Users |
| F03 | §§4, 6.1, 16 · P2 | Core + Pack | Maintain profile and preferences with name, email, education, degree, branch, graduation year, skills, projects, experience level and history, career goals, interests, roles and locations. Avoid repeated onboarding fields. Verify edits and reproducible report snapshots. | Phase 2 fields verified · projects, experience, career goals and future report snapshots pending |
| F04 | §§3–4 · P2 | Core | Dashboard shows profile, resumes, application progress, deadlines, learning and recent activity. Navigate to every module and settings. Include account, privacy and data controls, with provider settings where supported. Label unfinished modules. | Initial dashboard verified · eight upcoming modules, activity and settings pending |
| F05 | §§4, 6.2, 13 · P3 | Core | Accept private PDF resumes with type, signature, size and parsing checks. List only owned sources and versions with names, dates and processing states. View and select among originals. Test malformed, unsupported and oversized input. | Unbuilt |
| F06 | §§6.2, 14.1 · P3 | Core | Preserve original, extracted text, page metadata and structured contact, education, skills, projects, experience, certifications and achievements. Link evidence, review, correct and confirm fields. Test scans, failures, manual entry and retrieval after saving. | Unbuilt |
| F07 | §§9.2, 13 · P3 | Pack + Open | Replace or delete a source. Define retention first. Verify effects on private objects, parsed data, chunks, embeddings, evidence, generated artifacts and linked records. | Unbuilt |
| F08 | §§7–8 · P3–P4 | Core | Share one ingestion pipeline for resumes, JDs, interview material, learning and approved career documents. Normalize safely, overlap chunks, preserve metadata, embed and persist vectors with readiness and owner. Verify re-embedding after a model change. | Unbuilt |
| F09 | §§8, 13 · P4 | Core | Apply document access and metadata filters before semantic ranking. Build grounded context with valid source IDs, page and section. Test relevance, irrelevant results, missing evidence, incorrect citations, embedded instructions and cross-user isolation. | Unbuilt |
| F10 | §§4, 6.3 · P5 | Core | Paste and save a JD with optional company, role, location and URL. Extract title, summary, responsibilities, required and preferred skills, technical criteria, experience, education and keywords. Show incomplete fields for correction. JD file upload is optional. | Unbuilt |
| F11 | §§6.3, 14, 19 · P5 | Core + Open | Compare the selected resume and profile against every requirement. Preserve matched, partial, missing and unverified with evidence or reasons. Show relevant projects, experience, qualifications, gaps and next actions. Save input revisions. No inference of inability from absence. See D05. | Unbuilt |
| F12 | §§0, 6.3 · P5 | Pack | If a percentage is used, publish and test its calculation. Explain limitations. No ATS, shortlisting or hiring guarantees. | Unbuilt |
| F13 | §§6.4, 7 · P6 | Core | Rank demonstrated, partial and outstanding requirements using importance, prerequisites and stated availability. Build a time-bounded roadmap with weekly milestones, daily or scheduled tasks, topics, objectives, resources, effort, exercises, suggested projects and completion criteria. | Unbuilt |
| F14 | §§4, 6.4 · P6 | Core + Pack | Let the student accept, edit, reorder or dismiss tasks before saving. Update due dates, status, completion time and progress. Regenerate only with approval. Verify persistence and user isolation. | Unbuilt |
| F15 | §§6.5, 7, 11 · P7 | Core + Pack | Run the LangGraph tailoring workflow from one existing source, analyzed JD and reviewed profile. Reorder relevant projects and skills, improve clarity and use accurate JD wording in ATS-friendly output. | Unbuilt |
| F16 | §§8, 11, 14 · P7 | Core | Map every claim to supported facts or approved corrections. Detect added skills, stacks, false roles, employers, internships, projects, achievements, metrics, dates, degrees and certifications. Block preview until removed or corrected and revalidated. Show unsupported requirements as gaps. | Unbuilt |
| F17 | §§6.5, 9, 11 · P7 | Core | Persist immutable version ID and number, source and JD IDs, profile snapshot, structured content, hash, evidence, validation report, generation time, private export references and unlock state. Editing or regeneration starts a new locked version and quiz. | Unbuilt |
| F18 | §§4, 11 · P7 | Core | Show read-only preview, evidence, changes and lock reason after validation. Disable export while locked and explain copying limitations. No direct file link. Confirm direct API denial. | Unbuilt |
| F19 | §§6.6, 12 · P7 | Core + Baseline | One active quiz per version, exactly five questions grounded in projects, technologies, changes and claim ownership, JD fit and gaps. Validate clear answer keys. Single-answer MCQs are proposed. Keep answers private before submission. | Unbuilt |
| F20 | §§9, 12–13 · P7 | Core + Pack | Server validates five answers, grades privately, rate-limits and records attempts with revision, answers, score, result and time. Return explanations. Permit unlimited retakes. Verify the full matrix below. | Unbuilt |
| F21 | §§6.6, 11–13 · P7 | Core | Check session, owner, exact version, matching pass, idempotent unlock, format and private file existence before PDF or DOCX delivery. Reject foreign or stale grants, forged state and guessed URLs. | Unbuilt |
| F22 | §§4, 6.7 · P8 | Core + Pack | Choose role, JD, difficulty, focus and technical, HR, mixed or project-based practice. Use profile, resume and approved RAG resources. Save session, question plan and one answer at a time. Verify a complete text session. | Unbuilt |
| F23 | §§6.7, 7 · P8 | Core + Pack | Apply a stated rubric for correctness, completeness, clarity, relevance, structure and reasoning. Show strengths, omissions, improved answer, uncertainty and follow-up practice. Review progress across attempts and convert weaknesses into learning tasks. Avoid hiring judgments. | Unbuilt |
| F24 | §§4, 6.8 · P9 | Core + Pack | Create, read, update and delete own applications with company, role, optional JD, applied date, deadline, status, rounds, notes, next action and related version. Verify timestamped event history, list, dashboard, progress and company, role, status and date filters. | Unbuilt |
| F25 | §§6.8, 7 · P9 | Core + Pack | Cover Interested, Preparing, Applied, Online assessment, Interview, Offer and Rejected as example stages. Application Agent summarizes progress, prioritizes deadlines and suggests preparation or follow-ups. Student controls updates. No automatic contact or applications. | Unbuilt |
| F26 | §§2, 6.9, 15, 20 · P10 | Pack | Career Assistant uses authorized profile, resumes, JDs, matches, gaps, plans, interview resources, application history and supplied career documents. Explain feedback, organize study, practise questions and summarize applications. Show scope, citations and clarification when evidence conflicts or is absent. | Unbuilt |
| F27 | §§6.9, 7, 13 · P10 | Pack | Keep secure, inspectable user-scoped conversation history. Limit tool calls to approved operations. Confirm important mutations. Test foreign conversations, unauthorized actions and unsupported company or vacancy claims. | Unbuilt |

## Shared requirements

| ID | Source | Verification target | Status |
| --- | --- | --- | --- |
| S01 | §§3–4, 14 · P2–P11 | Professional, consistent desktop and mobile layouts, semantic forms, keyboard navigation, contrast, labels, owner-filtered lists and details, loading, empty, success, error and progress states. | Partial · health and responsive account pages |
| S02 | §§5, 9–10 · P1–P11 | Modular boundaries, validated requests and responses, type hints, migration-managed schema, owner-safe relationships, pagination, safe errors, idempotent retryable operations and 202 with status for long work. | Partial · API, account ownership and migrations verified |
| S03 | §§7, 13–14 · P3–P11 | Narrow agent tools and schemas, minimal state, authorized recovery, observable run IDs, sanitized failures, bounded retries, timeouts, rate and cost limits. Verify no duplicate versions on retry. | Unbuilt |
| S04 | §§8, 9, 13 · P2–P11 | Authenticate every protected route. Scope parent and child records, vectors, files and jobs. Review database permissions and row-level security where supported. Deny foreign IDs without existence disclosure. | Partial · profile isolation tested, RLS and future resources pending |
| S05 | §§13–14, 17 · P1–P11 | Private buckets, no permanent public URLs, server secrets, no sensitive logs or prompts, minimal personal context, deletion flow, injection resistance and explicit approval for external effects. Check client bundles and logs. | Partial · configuration, private cookies, CSRF controls and safe errors |
| S06 | §§14–17 · P11 | Evaluate extraction, retrieval, factual support, quiz correctness and interview quality on test data. Run unit, API, integration, security, regression and end-to-end suites. Record actual results and remaining risks. | Release verification pending · foundation and account suites passed locally |
| S07 | §§16–17, 20 · P11 | Verify reproducible Docker setup, blank env examples, staging migrations, HTTPS, web/API/worker deployment, private storage, health, monitoring, backups, recovery, README and deployment instructions before release. | Release verification pending · local setup and health verified |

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

On 24 December 2026, **12/12 backend tests and 3/3 browser tests passed** locally. F01 also passed the PostgreSQL outage and recovery check, Alembic verification, frontend production build, ESLint and Ruff checks. Docker Compose and remote GitHub Actions remain untested. These results cover the local foundation only. No product acceptance criterion has been executed.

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
| AC-01 | F02, S04 | Anonymous access denied for profile, resumes, JDs and applications. | Partial · profile denial passed, other routes unbuilt |
| AC-02 | F05–F06 | Valid PDF parsed and visible only to owner. | Not run |
| AC-03 | F10 | Pasted JD yields responsibilities and required/preferred skills. | Not run |
| AC-04 | F11 | Every requirement labeled with evidence or an explanation. | Not run |
| AC-05 | F13–F14 | Review a plan and persist task completion. | Not run |
| AC-06 | F15, F17 | Tailored version uses selected resume and JD. | Not run |
| AC-07 | F16 | Validator detects unsupported claims and prevents fabrication. | Not run |
| AC-08 | F18, F21 | Preview accessible, export denied before pass. | Not run |
| AC-09 | F19 | Active version quiz has exactly five questions. | Not run |
| AC-10 | F20–F21 | 3/5 fails, no grant and direct request denied. | Not run |
| AC-11 | F20–F21 | 4/5 passes and permits exact version download. | Not run |
| AC-12 | F20–F21 | 5/5 passes and permits exact version download. | Not run |
| AC-13 | F17, F21 | Passing A leaves regenerated B locked. | Not run |
| AC-14 | F20–F21 | Client state or forged score/pass flag cannot grant access. | Not run |
| AC-15 | F22–F23 | Answers persist and feedback follows rubric. | Not run |
| AC-16 | F24–F25 | Owner creates, updates and views applications and events. | Not run |
| AC-17 | F26–F27 | Private retrieval scoped and used sources cited. | Not run |
| AC-18 | S03 | Long workflows expose run ID, state and safe errors. | Not run |

## Quiz matrix

Test each case independently with a previously locked version, authenticated owner and existing file. Verify the saved attempt, entitlement and a direct download request. Repeat for each supported export format.

| Correct | Server result | Unlock for this version | Direct download | Test status |
| --- | --- | --- | --- | --- |
| 0/5 | Fail | None | Denied | Not run |
| 1/5 | Fail | None | Denied | Not run |
| 2/5 | Fail | None | Denied | Not run |
| 3/5 | Fail | None | Denied | Not run |
| 4/5 | Pass | Granted | Allowed | Not run |
| 5/5 | Pass | Granted | Allowed | Not run |

Also exercise failed then passing retakes, repeat submissions, malformed answers, wrong quiz revision, foreign user, old attempt against a new version, edit and regeneration, missing object, unavailable quiz service and storage outage. No failure may create an entitlement.

## Updating the report

For each change, record implementation files, migration identifiers where relevant, test commands, results and residual gaps beside the affected IDs. Promote a feature to verified only when UI, API, persistence, authorization, failure handling and tests have been demonstrated. Track deferred capabilities separately in [decisions](decisions.md#deferred-scope).
