# CareerPilot AI architecture

**Local product and staging architecture.** Based on [PDF v1.0](CareerPilot_AI_Source_of_Truth_Specification.pdf) §§1–14 and 17 and the numbered task pack. See [decisions](decisions.md) for status and conflicts, [traceability](requirements-traceability.md) for verification and [roadmap](implementation-roadmap.md) for sequencing.

## Phase 10 operations

The server issues a fresh ID for every HTTP request, independent of a client idempotency key. A request-local context carries it into the background task. Job, learning, tailoring, interview, application review and career chat events record the committed stage, server run UUID, request ID, UTC time and a controlled error code when applicable. The context resets when the request finishes. A replay gets another request ID and can return an existing run. An expired workflow or crash can leave a partial event sequence. Query its authenticated status before retrying.

The [deployment entry point](../backend/app/database/deploy.py) is for a dedicated cluster. The API refuses the staging owner username or a migration-only runtime password variable in deployed mode. Only the migration service gets both credentials. The runtime role can read and insert quizzes, attempts and grants. It cannot alter or delete existing rows in those tables. Student isolation still relies on session-scoped application checks and same-owner foreign keys. See [D44](decisions.md) and [deployment](deployment.md).

[Private staging](deployment.md) uses the same application in a separate Compose project. The only host binding is the Next.js loopback port. Browsers use the same-origin proxy for health when no public origin was compiled. Other guarded reads and writes preserve their existing allowlists. API documentation is disabled for staging and production. Request IDs originate at FastAPI and pass through the web handler. The API logs templated routes and timings including background execution. Status records remain the source of truth for each workflow. Never infer completion from HTTP 202.

`GET /api/v1/ready` checks the expected Alembic revision, vector extension, temporary private-file round trip and required model files. It returns 503 on a failed check. Staging and production also require HTTPS origins, explicit private storage, credentials, local providers and successful startup inference. Startup inference checks model usability once. Readiness does not rerun generation. Outside deployment, disabled adapters are labeled disabled. An absent local storage root fails readiness until provisioned. Keep the health route for liveness.

ASGI admission limits non-upload bodies to 2 MiB and upload requests to the configured file limit plus 8192 bytes. Enforce the limit on declared and received bytes. FastAPI validates file bytes separately. The PDF worker inherits only temporary and Windows system paths. It rejects interactive forms, attachments, additional actions, unsafe annotation types and non-allowlisted URI schemes. The private original is still untrusted. The worker is time-limited and has no hard process memory ceiling.

The admission map stores only digests, counters and expirations. Each fixed window starts on first use, expires after 60 seconds and counts successes as well as failures. Registration allows 5 per normalized email, login 10 per normalized email, PDF uploads 30 per account and RAG POSTs plus study ingestion 60 per account. There are at most 10,000 active keys per process. Restart clears the windows. Keep the independent per-version quiz and per-workflow admission rules. Use trusted edge throttling for unauthenticated source traffic. The deployment has one API process. Distribution would require shared admission and worker coordination.

Career chat checks for eligible documents before embedding. Each ranking query independently reapplies live scope. Reviewed relational facts can still support a reply. The adapter resets Qwen state after a failed completion. SQLAlchemy protects query parameters and the Compose deployment disables Uvicorn access logs. Session checks, private downloads and the five-question rule are unchanged.

## Running foundation

The Phase 1 public health page remains at `/`. The Next.js App Router serves the development status page. In development a client component calls the configured FastAPI origin directly on mount and manual refresh. The client aborts after eight seconds, checks the response shape and distinguishes a database outage from an unreachable API. It displays the time of the last completed check.

```text
Next.js on 127.0.0.1:3000
  → GET http://127.0.0.1:8000/api/v1/health
  → FastAPI route and Pydantic response
  → SQLAlchemy pool and psycopg 3
  → PostgreSQL 17 on 127.0.0.1:5432, SELECT 1
```

The public health route returns HTTP 200 with `backend=running` and `database=connected` or `database=unavailable`. Responses disable caching. The FastAPI factory loads validated settings, limits CORS to configured origins, registers safe JSON errors and exposes `/docs`, `/redoc` and `/openapi.json`. In deployed environments the documentation routes are disabled. The application lifespan creates and disposes the engine. Connections are checked on checkout and released after the query. Pool wait, connect and statement timeouts are bounded.

Alembic shares the configured PostgreSQL database and declarative registry. The original `0001_foundation` revision created only the `alembic_version` tracking table. See [local setup](../README.md) for current startup commands.

## Student accounts and profiles

**Implemented in Phase 2.** The approved provider is FastAPI Users. Credentials stay within the local Next.js and FastAPI system. The provider manager validates passwords using its own password helper. The application never implements password hashing. The login identifier is the account's canonical lowercase email. The profile always reads that address from the authenticated identity. Mailbox ownership verification is not configured.

| FastAPI operation | Contract |
| --- | --- |
| `POST /api/v1/auth/register` | Accept full_name, email, password and confirm_password. Enforce matching 12–128 character passwords. Atomically create one identity and one profile. Return 201, 409 for conflicts or 422 for invalid input. |
| `POST /api/v1/auth/login` | Authenticate email and password. Return 204 with a session cookie and a first-login header when applicable. Invalid credentials return 401. |
| `POST /api/v1/auth/logout` | Require the active session, destroy the provider token and expire the cookie. Return 204. |
| `GET /api/v1/profile/me` | Resolve the authenticated owner, load their profile and return the identity email, timestamps and completion. |
| `PUT /api/v1/profile/me` | Validate the supplied subset, update only the authenticated owner's row and return the saved profile. Omitted values remain unchanged. Explicit null clears optional scalars and an empty array clears a list. Blank names, unsupported fields, user IDs and email overrides are rejected. |
| `GET /api/v1/profile/completion` | Return completed field count, total and integer percent. The dashboard uses the equivalent value already in the profile response. |

**Request path.** The browser posts account changes and profile edits through a Next.js handler that allowlists four account writes and the resume operations documented below. FastAPI requires an allowed Origin and `X-CareerPilot: 1` on these mutations, with explicit CORS settings. Server-rendered pages request the profile directly from FastAPI, forwarding only the session cookie. Responses are private and uncached. Invalid, expired, deleted and inactive identities fail authentication. A missing profile produces a safe 404. No route accepts an owner selector.

**Session lifecycle.** The provider issues an opaque random token in `__Host-careerpilot` with Secure, HttpOnly, SameSite=Lax and path `/`. Only its SHA-256 digest is persisted. FastAPI Users checks the database session age and associated active identity on each protected request. No JWT issuer, audience or signature is involved. Expiration uses a fixed lifetime (default one day). The server supplies the expiry time to the UI to redirect an idle page. Logout revokes the current token and notifies other tabs. Independent sessions remain separate.

**Migration and ownership.** [Revision 0002](../backend/migrations/versions/0002_student_accounts.py) creates UUID-keyed `auth_users` with the provider password hash, status flags, unique lowercase email index and last login. `auth_sessions` has a digest primary key plus owner and creation-time indexes. `student_profiles.user_id` is both primary key and owner foreign key. Both child tables cascade on identity deletion. The profile holds name, optional phone, college, degree, branch, graduation year, four PostgreSQL text arrays and creation/update timestamps. Access is enforced in FastAPI and owner-filtered SQL. Database row-level security remains pending.

**Completion.** Name, identity email, college, degree, branch, graduation year, skills, interests, target roles and locations have equal weight. Each nonempty field contributes 10 percentage points. Phone is excluded. Completion does not gate access. The UI accepts comma-separated lists and submits changed fields. First login opens optional profile setup. Subsequent logins open the dashboard.

The library, retrieval, Job Matcher, learning and Resume Tailor sections describe implemented flows. Future modules are design guidance.

## Private resume library

The dashboard opens `/resumes`. The other pages are `/resumes/upload`, `/resumes/[resumeId]` for history and `/resumes/[resumeId]/versions/[versionId]` for review. Server-rendered reads forward the opaque cookie. The same-origin handler restricts methods and paths, streams multipart bodies and previews, and forwards the origin and custom header for FastAPI mutation checks. Responses use private, no-store caching. The UI reports uploading and processing during one request. The database only publishes committed results.

The [router](../backend/app/api/routes/resumes.py) uses the existing session dependency. Paths below are relative to `/api/v1/resumes`. For each child operation the service checks both IDs against the owner derived from the session. Anonymous requests with valid request headers receive 401, disallowed mutation origins 403 and foreign or hidden records 404. No storage ID is returned.

| Method | Suffix | Contract |
| --- | --- | --- |
| GET | root | Owner library with `page`, `page_size` (default 10, maximum 50), `trash` (default false), and total. |
| GET | `/limits` | Authenticated size and page limits. An optional `rid` checks access before replacement. |
| POST | root or `/{rid}/versions` | One multipart `file` with Content-Length. Create a new source or append a version, returning metadata with 201. |
| GET | `/{rid}` or `/{rid}/versions` | Current summary or descending metadata history including individually trashed versions. |
| GET | `/{rid}/versions/{vid}` | Original page text, normalized text, extraction, draft, corrections and review timestamps. |
| GET | `/{rid}/versions/{vid}/preview` | Stream the original PDF inline under a fixed filename after authorization. |
| PUT | `/{rid}/versions/{vid}/extracted-data` | Submit the complete structured `data` and explicit boolean `confirm`. |
| POST | `/{rid}/versions/{vid}/retry` | Retry failed structured extraction from persisted page text. A successful draft or prior corrections prevent retry. |
| DELETE | `/{rid}` or `/{rid}/versions/{vid}` | Move to private trash, returning 204. Deleting the last active version alone returns 409. |
| POST | `/{rid}/restore` or `/{rid}/versions/{vid}/restore` | Restore the selected item and return 204. Restore the parent first. |

[Migration 0003](../backend/migrations/versions/0003_resume_library.py) adds one `resumes` parent per source, with owner FK to `auth_users`, creation and trash times and a monotonic counter. Each `resume_versions` row has a UUID, composite parent/owner FK, unique number within the parent, unique private object UUID, display filename, media type, size, upload time, state and separate correction, confirmation and trash timestamps. JSONB columns hold ordered pages, extraction metadata, original proposed facts and optional corrections. They are deferred for metadata reads. Owner, deletion and ordering indexes support lists. Parent row locks serialize numbering and trash operations. The highest active number is current. Restoring the parent retains individual trash flags.

The [file service](../backend/app/services/resume_files.py) rejects unsafe names, unsupported extension or MIME, over-limit uploads and invalid PDF headers or EOF. It writes through the [private storage interface](../backend/app/storage/resumes.py) with exclusive random names and bounded chunks. The local adapter has no public mount. FastAPI releases the authentication connection before parsing. A semaphore admits two simultaneous uploads per process. A time-limited [pypdf subprocess](../backend/app/services/pdf_worker.py) reads a private file handle with strict parsing, selected 12 MiB decompression limits and [configurable limits](../README.md#environment-variables). It rejects encrypted, malformed and over-limit documents, catalog-level automatic actions, named scripts and embedded file trees. It produces ordered page text, including blank pages. Temporary upload resources close after reading. Failed uploads and failed database writes trigger file cleanup. A process crash between stores can leave an orphan. File and database transactions cannot commit atomically.

The [deterministic extractor](../backend/app/services/resume_parser.py) uses explicit headings, contact patterns, labels and date ranges. [Pydantic schemas](../backend/app/schemas/resume.py) validate personal details, links, summary, skill categories, education, employment, projects, certifications and achievements. Missing values stay null or empty. Metadata includes the parser, normalized character and page counts, insufficient-text flag and exact matching page numbers by field path. Matches can be ambiguous. Always check the source. Page order, identifiers, ownership and untouched evidence feed the shared retrieval layer below after explicit confirmation.

Fewer than 30 alphanumeric characters triggers a scan warning. Suggestions start in `needs_review`. The saved correction overrides the proposed fields for display. Confirmation of nonempty details sets `ready` only with sufficient text. Saving a draft clears confirmation. A field extractor failure persists `failed` with the source intact. PDF-level rejection creates no version. An original PDF preview is separate from a generated export.

## Product and journey

A student maintains one private career workspace. A reviewed resume and profile provide evidence for comparing a job description (JD), preparing a truthful application and deciding what to learn. The student can inspect the sources, correct errors and understand a tailored resume before downloading it.

1. Register or sign in. Complete onboarding or return to the dashboard. Select a reviewed source PDF and paste a JD.
2. Inspect the structured requirements and the evidence for each match. Turn gaps into a plan using the student's time budget.
3. Generate and validate a version against those sources. Review the locked preview, take the five-question quiz and retry with explanations when needed. A passing result enables export of that version.
4. Link a version to an application, track deadlines, practise interviews and feed weak areas back into learning. Ask the assistant about authorized records and approved reference material at any stage.

## System boundaries

```text
Browser → Next.js web app → FastAPI routers → services → repositories → PostgreSQL + pgvector
                │                 │             │
                │                 │             ├─ file processing and private storage adapter
                └─ auth provider ─┘             └─ tracked jobs → worker → workflows and shared RAG
                                                                  └─ configured model adapters
```

Use a modular monolith. The worker runs backend modules and shares their authorization and persistence rules. The UI presents typed data, validates forms and polls progress. Routers validate requests and sessions. Services enforce permissions, business rules, grading, exports and writes. Repositories constrain queries by owner. Models have no unrestricted database or storage access.

The implemented web stack is Next.js, React, TypeScript and Tailwind CSS. The API baseline is Python, FastAPI and Pydantic. PostgreSQL backs the foundation. FastAPI Users supplies local authentication. PostgreSQL with pgvector stores the evidence index. Private Supabase Storage remains a proposal. LangGraph runs the P5 analysis workflow. No separate vector service is proposed.

## Proposed repository layout

The tree below shows the target layout including future modules. Phase 1 also uses `backend/app/database/` for the engine, `scripts/` for setup, `frontend/tests/` for Playwright and `.github/workflows/` for basic CI.

```text
AGENTS.md
README.md
.gitignore
docs/                         source PDF, requirements, decisions, architecture, roadmap
frontend/
  app/                        routes, layouts, protected navigation
  components/                 accessible shared UI
  features/
    auth/  profile/  resumes/  jobs/  matching/
    resume-tailor/  learning/  interviews/  applications/  career-chat/
  lib/  types/                API client, validation and contracts
  .env.example
backend/
  app/
    main.py
    core/                     config, logging, errors, session validation
    api/  schemas/            routers, dependencies and typed DTOs
    models/  repositories/    persistence and owner-scoped queries
    services/                 domain rules, file processing, rendering and grading
    storage/                  private object access
    rag/  agents/  prompts/   retrieval, graphs and versioned instructions
    workers/                  background tasks, retries and cleanup
  migrations/  tests/
  requirements.txt
  .env.example
infra/
  docker-compose.yml
```

## Frontend pages

Paths follow PDF §4.2 as suggestions. The experience must cover the behaviors regardless of final routing.

| Suggested route | Student action and visible result |
| --- | --- |
| `/auth/sign-in`, `/auth/sign-up` | The PDF suggested these paths. Phase 2 uses `/login` and `/register` for validation, session handling and logout. |
| `/onboarding` | Phase 2 uses `/profile?welcome=1` for optional first-login setup. |
| `/dashboard` | Review profile, resume status, active applications, upcoming deadlines, learning progress and recent agent activity. Navigate to each module. |
| `/profile` | Edit education, degree, branch, graduation year, projects, experience, skills, interests, target roles, locations and goals. |
| `/resumes`, `/resumes/upload` | View own originals and generated versions, names, dates and processing state. Upload, inspect, confirm, correct, replace or delete. |
| `/jobs/new`, `/jobs/[id]/analysis` | Paste a JD with optional company, role, location and URL. Review extracted fields, evidence, gaps, qualifications and next steps. |
| `/skill-roadmap/[id]` | Review priorities, weekly goals, activities, resources, effort, dates, completion criteria and progress. Edit or approve regeneration. |
| `/resume-tailor` | Select one existing source and one analyzed JD. Track generation. |
| `/resume-tailor/[id]` | Inspect read-only content, changes, evidence, validation and reason for lock. No export while locked. |
| Quiz panel on the version page | Answer five questions with progress. Review score, explanations, retake and authorized export actions. |
| `/interviews`, `/interviews/new`, `/interviews/[id]`, `/learning/practice` | Choose role, JD, mode, topic and difficulty. Answer one question at a time and review evaluation, practice and history. |
| `/applications`, `/applications/[id]` | Filter list and progress dashboard. Edit records, rounds, events, deadlines, linked version, next action and notes. |
| `/career-assistant` | Inspect conversation history, document scope, citations and requests for confirmation. |
| `/settings` | Manage account, privacy, data controls and connected model settings where supported. |

Use consistent responsive components, spacing, typography and colors. Provide keyboard access, semantic forms, labels, contrast and visible empty, loading, progress, success and failure states. Mark modules in development until the backend exists. Never display a simulated successful operation.

## Backend contract

The 26 proposed operations from PDF §10 are relative to `/api/v1`. The implemented account and resume contracts above supersede the suggested profile and library routes. The Job Matcher contract below supersedes the suggested singular match route. See [Learning roadmap](#learning-roadmap) and [Resume Tailor](#resume-tailor) for P6 and P7 operations and [Interview Coach](#interview-api) for P8. Other product routes are pending. Resolve resource IDs within the authenticated scope, including every linked ID in a request body.

| Group | Suggested operations | Responsibility |
| --- | --- | --- |
| Profile | `POST /profile`, `GET /profile` | Upsert or read the current student's profile and track changes. |
| Library | `POST /resumes`, `GET /resumes`, `GET /resumes/{id}`, `PATCH /resumes/{id}` | Upload, list, view parsed fields and correct or confirm them. |
| JD and matching | `POST /jobs`, `POST /jobs/{id}/analyze`, `GET /jobs/{id}/match` | Store inputs, run analysis and return saved evidence and gaps. |
| Learning | `POST /learning-plans`, `GET /learning-plans`, `PATCH /learning-tasks/{id}` | Generate, list and update progress or dates. |
| Tailoring | `POST /resume-tailors`, `GET /resume-tailors/{id}/status`, `GET /resume-tailors/{id}/preview` | Start generation and retrieve status, validated preview and report. |
| Quiz | `GET /resume-tailors/{id}/quiz`, `POST /resume-tailors/{id}/attempts` | Fetch the active quiz and submit answers for private grading. |
| Export | `GET /resume-tailors/{id}/download/pdf` | Authorize the requested format for the exact version. Apply the same checks to DOCX. |
| Interview | `POST /interviews`, `POST /interviews/{id}/answers`, `GET /interviews/{id}/feedback` | Start, persist the answer loop and return evaluation. |
| Tracking | `POST /applications`, `GET /applications`, `PATCH /applications/{id}`, `POST /applications/{id}/events` | Create, filter by status/company/role/date, update and append events. |
| Assistant | `POST /career-chat/conversations/{id}/messages` | Queue a grounded answer and return its run. |
| Progress | `GET /agent-runs/{id}` | Retrieve safe state, progress and error details. |

**Contracts to define during implementation.** The suggested list does not cover every operation. Specify dashboard aggregation, profile deletion and settings, private original viewing, source replacement and deletion, JD selection and correction, plan review and regeneration, version editing, history reads, application detail and deletion, assistant approvals and user data deletion as their modules are built.

Use typed schemas, safe error codes and messages, pagination and idempotency keys for retryable submissions or creation. Return HTTP 202 and an owner-scoped run reference for long tasks. Use bounded retries and safe recovery. Keep storage paths, private answer keys, credentials and internal prompts out of API payloads.

## Relational model

PDF §9 lists 21 logical tables. The auth provider supplies user identity. Scope private rows by owner directly or through enforced parent relationships, timestamp changes and apply row-level security where supported. Use migrations. The implemented account and source tables are described above. See Job Matcher for the current report snapshot format.

| Entity | Relationships and state |
| --- | --- |
| `student_profiles` | User, education, skills, projects, experience, preferences, goals, target roles and update time. Pin a reproducible profile snapshot to each result. |
| `resumes` | Many per user. Original filename, private object reference, parse state, original extracted text, page metadata, structured fields, review and corrections. |
| `documents` | Registry with owner or approved access scope, source type and ID, private reference and ingestion state. |
| `document_chunks` | Many per document. Inherit owner, text, embedding, page, section and metadata. |
| `job_descriptions` | User, company, role, location, source URL, supplied text and reviewed extraction. |
| `job_matches` | Many per source and JD. Pin the resume revision, profile snapshot, JD, result and evidence at analysis time. |
| `skill_gaps` | Match, skill, classification, priority and evidence or reason. |
| `learning_plans` | Match, owner, title, target date and status. Support successive reviewed plans. |
| `learning_tasks` | Parent plan, ordered objectives, activity, effort, resources, criteria, due date, status and completion time. |
| `tailored_resumes` | One immutable content version per row. Owner, source, JD, profile snapshot, version number, content, hash, generation time, validation report, private PDF/DOCX references and lifecycle state. |
| `resume_evidence` | Map each claim path to supporting chunk IDs or source facts and validation status. Multiple references may support a claim. |
| `resume_quizzes` | One active quiz per tailored version. Fixed questions and private key. |
| `quiz_attempts` | User and exact quiz revision, answers, score, pass flag and submission time. Many attempts per quiz. |
| `resume_unlocks` | Unique entitlement per user and immutable version referencing a matching passing attempt and unlock time. |
| `interview_sessions` | User, optional match, settings, private plan, run, progress, score and structured result. |
| `interview_answers` | Owner, session, question, position, response, submission key and timestamp. |
| `interview_practice` | Owner, session, answer, topic, exercise, decision and completion time. |
| `applications` | User, company, role, optional JD, linked resume version, application date, deadline, status, notes and next action. |
| `application_events` | Many per application. Timestamped status changes, rounds and activity notes. |
| `conversations` | User, title and creation time. |
| `messages` | Conversation, role, content, citations and timestamp. |
| `agent_runs` | User, workflow, state, input/output references, error code, start and completion times. |

The field descriptions include workflow needs beyond the sample columns. P7 groups immutable versions by owner and match report (D32). Enforce same-owner links from reports, versions, applications and children. Never overwrite a source revision that a prior report needs without addressing retention.

## Shared retrieval

The [RAG package](../backend/app/rag/ingest.py) uses dependency injection for `EmbeddingProvider.embed_documents`, `embed_query` and `LLMProvider.generate_answer`. The [local adapters](../backend/app/rag/local.py) lazily load approved weights. Resume and approved private study sources have separate retrieval scopes. Profile and correction facts stay in relational storage. No new UI or third-party document store is involved.

### Ingestion and lifecycle

1. The owner confirms a readable version. Within the review transaction, register one document per source type and version UUID. Parent resume ID and version number come from the protected source join. Active status, both trash flags, owner and confirmation are checked on ingestion, search, citation reads and again after generation. Only the original extracted pages supply evidence. Reconfirming corrected fields never attributes edits to the PDF.
2. FastAPI background tasks run after commit with independent database sessions. Two ingestion slots per process, a row lock, UUID attempt token and four-minute lease prevent concurrent duplicate work. The runner releases its connection during inference. A failed or expired attempt can be resubmitted. Local tasks do not survive process exit. Use backfill to recover pending work. No polling of library reads or distributed queue.
3. Preserve page order and normalize whitespace with the existing parser utilities. Split on recognized source headings, prefer lines, sentences and words, then bound by 600 characters and MiniLM's 254 content WordPieces plus two special tokens. Up to 80 characters overlap within a section. Short spans can overlap less. These reversible defaults leave room for compact resume sections and dense technical terms. Offsets are zero-based and end-exclusive within the normalized page. Missing section or page metadata stays null. Identical text is kept at its first occurrence. Chunk IDs derive from the document UUID, page, offset and content hash.
4. Batch up to 16 inputs, cap one job at 2048 chunks and 180 seconds, and reject malformed, non-finite, zero or wrong-size embeddings. Calls time out after 65 seconds. Only explicitly transient errors get one retry. Native inference may finish after the caller times out. MiniLM applies attention-mask mean pooling and unit normalization. Only a complete batch set replaces prior chunks in one transaction. Explicit re-indexing can replace superseded index rows. Trash never purges anything.
5. [Migration 0004](../backend/migrations/versions/0004_rag_documents.py) adds a same-owner version FK, unique source registry, document and chunk scope indexes, ordered unique chunk positions and a composite document/owner/model/dimension FK. The column is unbounded `vector` with a `vector_dims` check, allowing staged migration between spaces. Indexed rows must match the configured provider, model revision, dimensions and ingestion version. Deploy a compatible adapter before changing dimensions. Backfill with `--reindex`. A fixed-dimension column or future approximate index would require a separate schema migration. Downgrade removes the index tables and additional version constraint, retaining the shared extension.

### Retrieval and grounding

The [SQL service](../backend/app/rag/retrieval.py) computes one query embedding. A materialized PostgreSQL CTE restricts ownership on all four tables, availability, index space, source and optional metadata before exact distance ordering and top-k. Cosine uses one minus distance. L2 uses one divided by one plus distance. Higher scores indicate closer vectors. They are neither probabilities nor proof. No approximate vector index is installed.

The [context builder](../backend/app/rag/grounding.py) deduplicates hashes, skips suspicious instruction patterns and fits whole evidence spans into a conservative byte-based budget. The local adapter checks final token length. System instructions are separate from JSON-encoded data with escaped control delimiters. Qwen outputs a constrained JSON line selection or abstention. The response quotes that original line, avoiding generated claims and arbitrary links. Server checks require a retrieved chunk, exact source line, appropriate value shape for certain date, amount or contact questions, and a fresh authorized source read. Empty evidence or abstention yields an explicit insufficient-information answer. Unsupported citation IDs fail closed. These controls cannot establish semantic entailment or eliminate every injection risk.

### Authenticated retrieval API

The [router](../backend/app/api/routes/rag.py) uses the existing verified session, private no-store responses and mutation origin checks. All paths below are relative to `/api/v1/rag`. Requests cannot select an owner. A foreign status, chunk or ingestion ID returns 404. Foreign filters contribute no search results.

| Operation | Contract |
| --- | --- |
| `POST /documents/backfill` | Register eligible sources and schedule pending work for this student. Return 202 with per-document status and cursor. Query parameters are `cursor`, `limit` (1–25) and explicit `reindex`. |
| `POST /documents/{document_id}/ingest` | 202 and status location for scheduled work, 200 on compatible or in-progress repeats. Changes of model or ingestion configuration require `reindex=true`. |
| `GET /documents/{document_id}/status` | Registry ID, version UUID, model, dimensions, count, index time and safe state or error. States include pending, blocked, indexing, indexed, failed and reindex_required. |
| `POST /search` | Body contains `query` and optional `document_ids`, `source_type` (resume), `source_id`, `source_version`, `page_number`, `section`, `top_k` and `min_score`. Returns ranked hits, metric and insufficient-evidence flag. |
| `POST /query` | Same scope, with the server score floor enforced. Returns extractive answer, insufficient-evidence flag and verified citations. Missing provider configuration gives 503. |
| `GET /chunks/{chunk_id}` | Read a currently authorized cited chunk. Citations include document and chunk UUIDs, source type, parent ID, version UUID and number, page, section and chunk offsets. |

## Job Matcher

The authenticated dashboard links to `/jobs`. Use `/jobs/new` to paste or review imported text and `/jobs/[jobId]` for edits, version selection and paginated history. `/jobs/[jobId]/analysis/[matchId]` polls only the status projection while work is active. Refreshing a report never submits work. The same-origin handler allowlists writes and narrow read paths. Server-rendered pages read FastAPI directly with the session cookie. Responses are private and uncached. Every write uses the existing origin and header checks.

### Job API

The [router](../backend/app/api/routes/jobs.py) uses [typed contracts](../backend/app/schemas/jobs.py) and the existing verified session. Suffixes are relative to `/api/v1/jobs`. A foreign, mismatched or trashed source returns 404. Invalid inputs return 422. Conflicting revisions or an unavailable index return 409.

| Method | Suffix | Contract |
| --- | --- | --- |
| POST | root | 201. Required `description_text` (1–12000 characters after rejecting blank text), optional `company`, `role`, `location` (180 each) and inert HTTP(S) `source_url` (2048, no credentials). The UI supplies a UUID `request_id` for retries. |
| POST | `/pdf` | Import one multipart `file` under the resume limits. Reuse the private file adapter, validation, slots and bounded worker. Discard temporary bytes on return or failure. Review the extracted text in the editor before submitting it. No JD file URL, resume record or OCR. |
| GET | root or `/{jid}` | Current owner’s metadata list including last visible run or single saved description. Lists use `page` starting at 1, ten items and a `more` flag. Use `trash=true` for deleted jobs. |
| PUT | `/{jid}` | Replace fields with observed `revision`. Increment under lock. Past analyses retain their JD. Edits without an analysis do not create a separate report. |
| DELETE / POST | `/{jid}` / `/{jid}/restore` | 204. Reversible trash includes all reports. Trashing a source or version also hides its analyses. |
| POST | `/{jid}/analyze` | Supply `revision`, `resume_id`, `resume_version_id`, UUID `request_id` and optional `confirmed_profile_at` matching the displayed profile update timestamp. 202 with run ID and Location. Retry with the same key. A deliberate rerun uses a new key. |
| GET | `/{jid}/matches`, `/{jid}/matches/{mid}`, `/{jid}/matches/{mid}/status` | Paginated metadata, detailed snapshot and report, or lightweight run status and safe error code. |
| POST | `/{jid}/matches/{mid}/confirm-missing` | Require `confirm=true`, `requirement_id` on a partial or unverified finding and a new UUID `request_id`. 201 with a new report reference. The prior result stays unchanged. |

[Revision 0005](../backend/migrations/versions/0005_jobs_jobs.py) creates owner-indexed `job_descriptions` and `job_matches`. Composite FKs bind owner, JD, resume and version. Unique request keys are owner-scoped. A match row is also the run record. It stores JD revision, exact input JSONB, filename, version number, analysis version, selected fact snapshot, confirmation times, stage, safe error and timestamps. Only a completed run has result JSONB. The [repository](../backend/app/repositories/jobs.py) excludes JSONB and page text from lists and status reads. Confirmation reports copy the same inputs. Restoring trash restores access. The P6 tables reference these reports. There is no permanent purge.

### Graph and evidence rules

1. The API resolves a confirmed, active, compatible indexed version, snapshots reviewed fields and optionally the displayed profile skills, degree and branch. A stale profile timestamp fails. Interest, goals, contact, job titles and project titles never prove skills. The [graph](../backend/app/agents/jobs.py) runs after commit with independent sessions and tracing disabled. One active analysis per student, two process slots, 150 seconds total, six graph steps maximum and the existing 65-second adapter timeout bound work. Only explicit transient errors receive one retry. A status read or new submission marks an unfinished run over 180 seconds old interrupted. Restarting requires a new submission. Native work may finish after timeout.
2. **Analyzing.** The [JD analyzer](../backend/app/services/jd.py) segments lines, bullets, semicolons and sentences. It sends only numbered untrusted JD spans to the approved Qwen adapter. Constrained JSON and Pydantic require exactly one known label per span. Explicit headings override model labels. Code derives importance from source wording, preserves unspecified importance, splits simple lists and builds IDs, exact quotes, normalized text, review labels, keywords and an extractive overview. Summary falls back to the first three requirements. Ambiguity, injection markers, malformed output, missing labels or exceeding 40 spans, 480 characters per body, 48 requirements or the context budget can trigger review. Labeled fields and original text remain available for editing. Free-form labels can still be wrong.
3. **Retrieving.** The shared [ranking service](../backend/app/rag/retrieval.py) batches distinct category and requirement queries in groups of 16 using symmetric MiniLM. One materialized candidate set restricts active owner, parent, exact version UUID and compatible indexed documents before exact pgvector ordering. Each query uses the configured top-k, metric and floor. The context filter excludes suspicious or oversized hits. No PDF reread, reindexing, answer generation or model access to student records.
4. **Matching.** The [engine](../backend/app/services/matching.py) compares explicit phrases and limited aliases against typed, reviewed facts. It prefers semantically retrieved source support, then relevant projects and experience. A reviewed fact can support a result without a vector hit. A hit alone cannot. Match all explicit parts for matched, some for partial, and use unverified when ambiguous or unsupported. Missing requires the separate student action in D26. No duration calculation from dates, equivalence inference, numerical score or hiring forecast. Recommendations depend on the classification.
5. **Validating and saving.** Check one finding per requirement and source membership. Recheck active source, confirmation timestamp, index and fact identity. Verify cited IDs, page, section, offsets and unchanged text against scoped chunks in bulk. Corrections and profile fields cite their snapshot key only. Commit the validated result and terminal state together. On history reads suppress PDF references that no longer validate. History reports the facts as originally reviewed, even if later corrected. Failed runs expose only safe status and input context.

## Learning roadmap

P6 covers F13–F14 and AC-05. Open `/learning` for completed reports, `/learning?tab=plans` for drafts and history, `/learning/reports/[id]` to clarify and generate and `/learning/plans/[id]` for review, tracking and status. Each listing reads ten metadata records at a time. Job Matcher links directly to its selected report. All server reads forward the session cookie. The browser proxy allowlists writes and status reads.

### Learning API

The [router](../backend/app/api/routes/learning.py) uses [Pydantic contracts](../backend/app/schemas/learning.py), FastAPI Users, private no-store responses and origin and custom-header checks for writes. Routes are relative to `/api/v1/learning`. Invalid sessions return 401, bad mutation origins 403, hidden or foreign records 404, stale inputs 409 and invalid data or budgets 422.

| Operation | Behavior |
| --- | --- |
| GET `/reports`, GET `/reports/{mid}` | Paginate saved completed matches or resolve one analysis with original findings, authorized citations, latest answers, preliminary priorities and the latest nonfailed plan ID. |
| POST `/reports/{mid}/confirm` | Append a changed answer for an unverified requirement. Supply `requirement_id` and `answer` of `have`, `learn` or `unsure`. Return the updated analysis. |
| POST `/reports/{mid}/priorities` | Validate goal, minutes per study day, weekdays (Monday 0 through Sunday 6), start and target dates. Preview ordered topics without a model call. |
| POST `/materials` | Index approved private study text with title and `approved=true`. Return up to 20 recent compatible titles. |
| POST `/plans` | Supply UUID `request_id`, `job_match_id`, `clarification_id` and `preferences` from the review form. Regeneration also requires the latest `parent_id` and `confirm_regeneration=true`. Return 202, plan ID and status Location. Repeating the same key and inputs returns the run. |
| GET `/plans`, `/plans/{pid}/status`, `/plans/{pid}` | Paginated history, lightweight run metadata, or a full roadmap with source, weekly milestones, task status, dismissed items and derived progress. |
| POST `/plans/{pid}/tasks` | Add a student exercise with `related_task_id`, `fields` (title, description, minutes, due) and `criteria`. Return 201 and revised detail. |
| PUT `/plans/{pid}/tasks/{tid}` | Submit `fields` or an `action` of up, down, dismiss, start, complete or reopen. Return revised detail. |
| POST `/plans/{pid}/approve` | Accept the current nonempty draft. Require `replace=true` for a new version. Return the active plan. |

### From evidence to activities

1. The [analyzer](../backend/app/services/gaps.py) reads the immutable Phase 5 result with its exact JD, resume version and reviewed facts, including only previously opted-in profile evidence. Use the report role or first profile target as an editable goal. Reuse the matching criteria and evidence predicates to remove supported components, deduplicate canonical topics and exclude matched skills. Partial matches suggest only unsupported components. Keep unverified items out unless the student chooses learn. A have answer is a self-report, never new reviewed evidence. Preserve P5 confirmed missing and exclude already demonstrated components. Education, experience and certification remain visible but outside practice scheduling.
2. Required, unspecified and preferred contribute 6, 3 and 0 points. Add 2 for confirmed gaps or 1 for partial, 1 for an exact normalized topic in the goal, 2 if another selected topic depends on it and 1 for required topics if total available minutes are below 60 times topic count. High starts at 7 and medium at 4. Use low otherwise. Before time entry omit the scarce-time point. A heap chooses the highest scoring available topic, breaking ties by normalized name. Kahn’s algorithm rejects cycles. Only exact available edges in `REQUIRES` apply, including JavaScript before React or TypeScript, Python before pandas, Django or Flask and SQL before SQL joins. Never add a missing prerequisite to the report.
3. The [repository](../backend/app/repositories/learning.py) serializes starts per student and validates answers and budget. The [LangGraph workflow](../backend/app/agents/learning.py) takes the short eligible topic list, owner and plan summary. It checks source visibility, computes priorities and prerequisite order, retrieves study references, plans and validates. It rechecks the visible report and answer revision before atomic draft publication. No JD extraction, PDF parsing, hosted tracing or document text in graph state. One running plan per student, two process slots, six-step recursion limit, 240-second timeout, five-minute expiry on access or new work, sanitized failures and polling during generation. Restart interrupted work with a new request key. Native inference may outlive a timeout.
4. [Study retrieval](../backend/app/rag/study.py) uses expressly approved private text (40–6000 characters), the shared chunker, MiniLM, model and index compatibility, exact pgvector ranking and existing threshold. Both owner checks and the study-only filter precede ranking in a materialized query. Skip embedding without study sources. Batch up to 16 skills, check three candidates per topic and require the normalized topic in a passage. Reject known injection markers, keep retrieved text out of the model and resolve accessible references again in bulk on reads. A citation shows the note title, excerpt, document and chunk IDs. No independently vetted course library exists. On a miss show an unverified resource type and topic.
5. The [planner](../backend/app/services/planner.py) passes up to eight numbered topics per local Qwen call, with goal, priority, dependencies and time. The existing 4096-token adapter constrains keys and activity labels. Validate exact coverage and reject duplicate keys, malformed output and unknown labels. Each call has a 65-second timeout with one retry for explicit transient errors. Code expands explain, exercise, debug and project into 15, 30, 45 and 60 minute activities with objectives, examples and completion checks. Select a smaller activity when necessary. Require at least 15 minutes per initial topic. This baseline estimates practice effort, never mastery.
6. Use 15–480 minutes per selected day for 1–180 inclusive UTC dates, starting today or later. Cap topics at 48. Allocate initial practice in dependency order, add a recall round when each task can have its own day and rotate additional exercises for longer schedules. Reserve one date per available week before distributing remaining tasks. Divide shared days into equal maximum allowances. A week starts every seven days from the chosen start. Derive its objective, covered skills, expected outcome and tasks from the current schedule.

### Review and persistence

[Migration 0006](../backend/migrations/versions/0006_learning_roadmap.py) adds indexed, owner-bound `skill_gaps` (append-only answers with source and time), `learning_plans` (parent in the same match, request key, preferences, revision, approval and run state) and `learning_tasks` (ordered validated JSONB details, timestamps, state and completion time). It extends documents with a mutually exclusive study origin. Original classifications and evidence stay in job matches. Restore hidden jobs and resume versions to recover access. No purge. The downgrade to 0005 cannot represent retained study notes and fails if any exist.

Every task write and approval includes the observed plan revision. Lock the authorized plan, check the task belongs to it, validate the schedule and commit all changes together. Drafts allow up to 100 rows including dismissals. A reorder exchanges adjacent slots, date edits sort stably and the [validator](../backend/app/services/roadmap.py) checks unique active titles, prerequisites, dates and daily totals. Dismissed rows remain outside the schedule. Only the latest eligible draft with unchanged answers can be approved. Replacing a plan archives older ready versions for the report. They remain read-only with their tasks and timestamps. A new draft starts from the current analysis, so previously dismissed topics can reappear only after deliberate regeneration.

Active tasks can start, complete directly or after starting, reopen to not started and change pending dates. Completing the last task completes the plan. Reopening clears its current completion timestamp and reactivates the plan. Weekly and overall percentages are the integer floor of 100 times completed divided by all nondismissed tasks, or zero when empty. The server also derives counts, total minutes and overdue items. No client progress field is accepted.

## Resume Tailor

P7 covers F15–F21 and AC-06 through AC-14. The dashboard opens `/resume-tailor` for original selection, saved matches and history. A saved match can also open its own selection directly. `/resume-tailor/[id]` polls a real run until completion. The read-only preview shows changes, job alignment, field sources and the download rule. The library links to history. Polling stops on completion, error, unmount or 140 checks. The same page handles the quiz, grading feedback, previous attempts, downloads and revision controls. React escapes text. The preview offers no protection against screenshots or copying.

### Tailoring API

The [router](../backend/app/api/routes/tailor.py) uses [explicit public schemas](../backend/app/schemas/tailor.py). Paths below are relative to `/api/v1/resume-tailors`. All require the verified student session and use private no-store responses. Mutations require the existing allowed origin and custom header. Lists use a one-based page with ten items and a more flag.

| Method and path | Input and output |
| --- | --- |
| GET root | Visible run and version summaries, source IDs and edit settings. |
| GET `/sources/{rid}` | Completed reports on this original, optionally filtered by match UUID. Includes the exact resume version and JD revision. |
| POST root | Supply request_id, match_id, job_id, resume_id and resume_version_id. Optional parent_id and edits.first / edits.omit create another version. Returns 202, run UUID and status Location. Replaying an identical start returns the original run. |
| GET `/{vid}/status` | Stage, timestamps, version number when ready and safe error code on failure. |
| GET `/{vid}/preview` | Validated blocks, highlights, evidence, requirement labels, changes, hash, source, validation count and current permission. No manifest or URL. |
| GET `/{vid}/quiz` | Exactly five prompts and four shuffled text options each, all with opaque IDs. |
| POST `/{vid}/attempts` | Request UUID and exactly five question_id and option_id pairs. Returns 201, attempt ID, score, result, explanations, references and current permission. |
| GET `/{vid}/attempts` and `/{vid}/attempts/{aid}` | Paged summaries and individual feedback, scoped to this version. |
| GET `/{vid}/download/{fmt}` | Only pdf or docx. Returns an authorized attachment after checking the private bytes. |

Invalid session returns 401. Bad origin and locked downloads return 403. Foreign, hidden and unknown IDs return 404, as do premature preview and quiz requests. A stale source, active run or conflicting replay returns 409. Invalid bodies or formats return 422. Attempt bursts can return 429. A missing or changed file returns 503. An unlock is permission to request a file. The service tests availability on each request.

### Generation and evidence

1. The [repository](../backend/app/repositories/tailor.py) locks the student's profile for queue admission and verifies the full source tuple. The [bounded LangGraph workflow](../backend/app/agents/tailor.py) starts with the session owner, run reference and layout. One active run per owner, two slots per process, six graph steps maximum, a 150-second deadline including slot admission, graph and rendering, 65-second model calls and one transient retry. Expire unfinished runs after four minutes on status read or new start. The private handoff has no cancellation deadline. There is no external tracing or persistent graph checkpoint.
2. Load validates the saved JD revision and requirement spans, the original's ready state, exact confirmation timestamp and compatible indexed document. Rebuild the matchable source facts with the P5 snapshot function and require exact equality with the saved nonprofile entries. Reuse the selected report, opted-in profile snapshot and citations. Verify linked facts against the snapshot and batch-check cited chunks within the owner and exact version before writing. No new JD extraction, PDF parsing, similarity search or embedding. Release the database connection during inference.
3. Match uses existing classifications, including partial and unverified. The [writer](../backend/app/services/tailor.py) builds a catalog of reviewed fields and complete entities, using accepted corrections in place of parser proposals. Profile additions require a linked fact from the selected snapshot. Never attach a profile degree to an inferred institution. Omitted sections are excluded. At least one included field must support job alignment. The report still describes the full source.
4. Local Qwen selects feature, standard or concise for up to twelve ranked noncontact records using short excerpts, linked JD criteria, relevance and role. A strict JSON grammar and key checks constrain the response. Priority favors required evidence, with model choices guiding order and short templated highlights. Prose inside factual fields stays extractive. No job requirement becomes a new claim. The validator compares the entire multiset of records and fields, including their context and references, to the approved catalog. It blocks any mismatch. Highlights reuse exact validated fields. Store the excerpt, origin, field path, available pages, chunk IDs and requirement links with the version, plus validation outcome and supported count. The field count includes contact data. Dates and metrics are checked as part of the exact text. This tests source fidelity, not independent truth.
5. Build the quiz and [both exports](../backend/app/services/exports.py) before publishing. ReportLab and python-docx use the same ordered single-column paragraphs. Reject missing font glyphs, excess size, invalid files and text round-trip failures. Verify writes to server-generated private objects. Under row locks recheck source visibility, confirmation and the same indexed revision timestamp, allocate the next number and atomically commit ready content, canonical SHA-256, private manifest and quiz. Failure creates no preview. A failed run can be retried with a fresh request. Clean up staged files after recorded failure. An interrupted handoff may leave private orphans requiring reconciliation.

### Immutable versions and attempts

[Migration 0007](../backend/migrations/versions/0007_tailor_tailor.py) adds four tables. The tailored_resumes UUID identifies the run and version. The owner and immutable job_matches row fix the source resume version, JD snapshot, profile facts and report. Only ready versions receive a number unique within this owner's match. A composite parent FK prevents crossing reports. Owner and creation indexes support history. The resume_quizzes primary key is the version UUID. Its public questions and deferred private key are distinct JSONB columns, each constrained to length five. One version has one quiz. An update trigger protects ready rows and the quiz, attempt and grant records. Trash hides the corresponding history and files until restored.

The [quiz service](../backend/app/services/quiz.py) uses version content, field paths, order and saved JD classifications. Each question has a single correct option, explanation and reference. Reject publication if five distinct questions cannot be formed. The grade path loads the private key under the owned version lock, validates the exact set and membership of all answers and calculates the score. Each new submission stores answers in quiz_attempts with a unique request key. Identical retries return the same attempt. Conflicting reuse fails. After 30 accepted attempts per version in a rolling minute, wait before retrying. No lifetime cap.

The same transaction writes one resume_unlocks grant on the first 4/5 or 5/5. Its composite FK requires a passing attempt for this exact version and owner. Failed attempts stay in history. A later failure cannot revoke a prior pass. Every download joins the grant back to that attempt, checks the score and visibility, reads only the selected format within a 5 MiB bound and verifies SHA-256 before streaming. A missing grant or pass denies access. A new version always starts locked. See [decisions D32–D34](decisions.md) and the [test record](test-results.md#phase-7-results).

## Interview Coach

P8 implements F22–F23. The dashboard and student navigation open `/interviews`. History and actual total, active and completed counts are owner-filtered. The setup page at `/interviews/new` offers profile roles and custom text, optional confirmed skills or one paged P5 match. The session page at `/interviews/[id]` renders the current state and, once completed, its feedback. Learning links to `/learning/practice`. See [D35–D37](decisions.md), [verification](testing-strategy.md#phase-8-interview-tests) and [measurements](test-results.md#phase-8-results).

### Interview API

All operations sit under `/api/v1/interviews`. FastAPI verifies the student and request origin, uses typed projections and sets private no-store caching. The Next.js server reads private details. Browser writes and status reads use the existing same-origin allowlist. IDs below are UUIDs.

| Method and relative path | Result |
| --- | --- |
| POST collection | Start once per owner and request ID. Accept role, kind, difficulty, optional focus, count and optional match ID or confirmed profile timestamp. Active work returns 202, run ID and status location. |
| GET collection, GET `/stats` | Ten history records per page with more flag and optional role substring, kind and day in UTC. Counts require no plan or transcript load. |
| GET `/{id}`, GET `/{id}/status` | Resume with at most one question. Status omits question text. Return stage, index, evaluated count, run ID, timestamps, safe failure code and score when available. |
| POST `/{id}/answers` | Require current question ID, request ID and 1–1500 characters. Persist and advance, returning 200 or 202 for final evaluation. |
| POST `/{id}/transition` | Supply current run ID and retry a failure or abandon unfinished work. A retry receives a new run ID. |
| GET `/{id}/feedback` | Return the completed review, saved answers, approved note titles, comparison and current recommendations. |
| POST `/{id}/practice/{answer_id}`, GET `/practice` | Accept, dismiss, complete or reopen an eligible exercise. List accepted and completed tasks ten per page. |

Unavailable or foreign resources return 404. A stale or incompatible transition returns 409, invalid input 422 and admission limits 429. Authentication remains mandatory. The student cannot submit a score, status, owner or task body.

### Interview lifecycle and retrieval

[Migration 0008](../backend/migrations/versions/0008_interviews_coach.py) adds interview_sessions, interview_answers and interview_practice. Composite foreign keys bind every child and optional match to its owner. The immutable match resolves the JD revision and original resume version. The session stores settings, run, rubric, comparison signature, timestamps and progress. Deferred JSONB holds a bounded private plan and a single validated result. Indexed history reads avoid both payloads. Unique answer positions, questions and request IDs prevent duplicate advancement. Deletion of referenced rows is restricted. Trashed sources hide linked interviews, comparisons and practice until restored. Downgrading discards interview data.

The [planning graph](../backend/app/agents/interviews.py) moves creating through retrieval, generation and validation. It resolves reviewed facts via the same match validation as tailoring. P6 clarifications distinguish learning gaps. The planner uses JD criteria, reviewed project titles, skills, technologies and the presence of experience. It omits full private documents. Profile skills require an explicit timestamp check. With limited evidence it labels general practice and hypothetical projects. JD criteria are topics only. The role never creates an application.

Shared study retrieval batches distinct topics and skips embedding if there are no eligible notes. The materialized candidate set restricts owner, document type, version and index configuration before vector ranking. Notes require relevant text. Only scoped references are saved. The evaluator rechecks them in one batch. Treat answers, source labels and excerpts as untrusted input. Delimit records, reject instruction patterns and use server-defined grammars. Neither graph has model-controlled data tools or external writes. Tracing is disabled.

The [question generator](../backend/app/services/interview_questions.py) asks Qwen for one angle per slot. Code constrains phrasing to the category, actual source topics and level, resolves repeated angles and validates uniqueness, length and category coverage. It persists all 5–10 questions, guidance and optional note references before entering in_progress. The public projection omits guidance and future questions. Five is the reversible interview default. The resume quiz is separate.

Without focus or eligible source topics, technical prompts use general practice areas for the role, including frontend, backend, data and business analysis examples. With a full focus list, a JD criterion can share the last question. Planning records the index timestamp from the scoped match lookup. Publication locks the original, report and index and checks the same confirmation and index revision. If either changes the student receives a safe source error. The planner sees the presence of study material. Only the evaluator gets a short, filtered excerpt. An approved note is still untrusted.

Each answer locks the owned row, checks replay and current question and updates the index in the same transaction. The final answer sets answered_at and evaluating. The second graph reads the ordered transcript, releases the connection, evaluates one answer at a time and persists progress. Only a validated aggregate becomes completed. Every graph write checks owner, run and expected status. Failures retain answers. Retry uses the saved plan for evaluation. Abandoned and completed sessions reject edits. There is no long-lived graph checkpoint containing private documents.

Defaults include ten starts per owner per five minutes, a five-minute cooldown after three retries, two concurrent graph slots per process, a 65-second provider call timeout, one transient retry, one shorter retry for malformed assessments, 150 seconds for planning and 600 for evaluation. In-process tasks can be interrupted. A session or status read or another start expires active work older than twelve minutes. Polling stops after 240 checks, on exit or on error. A timed-out native call may finish in its worker thread. The application ignores stale results.

Creation, retry and final submission check for another live graph under the same student profile lock. The answer path takes the profile lock before the session lock to match decision and retry ordering. A conflicting final submission returns 409 before storing or advancing the answer. The student can retry with the same key and text. The lock is released before inference. The current session row stores one run identifier at a time and one terminal result. It is not a per-attempt audit log.

### Interview feedback and Learning

[Rubric coach-v2](../backend/app/services/interview_feedback.py) uses five ordered dimensions per question. Technical practice covers correctness, completeness, clarity, relevance and reasoning. HR covers specificity, structure, reflection, relevance and communication. Projects cover understanding, individual contribution, technical decisions, problem solving and trade-offs. Beginner responses need a simple example, intermediate responses reasoning and a limitation, advanced responses an alternative and a measurable trade-off.

The model must identify a specific point or omission before giving ratings. Local checks found identical zero ratings for both a supported SQL explanation and an unrelated answer with the earlier scores-first format. The final write stamps the actual grading version and its comparison signature, including for sessions started before an upgrade. A creation replay uses the original stored rubric. Earlier completed results stay intact and separate.

Scores are strict integers. Zero means absent, incorrect or unassessable, one partial and two supported. The overall indicator is floor of ten times the total divided by answer count. Topic averages use the same rule. Full dimensions count toward strengths. Other dimensions count as improvement opportunities and recur when seen at least twice. The transcript pairs each review with the actual answer and question, explanation, possible correction, alternative response, exercise and confidence. Explicit skips and filtered instructions receive zero and low confidence without model inference. Short answers and technical answers without supporting notes also carry low confidence. Model advice may be wrong. This indicator cannot predict selection.

Compare only the latest earlier visible completion with the same normalized role, kind, difficulty, length, ordered focus, source and rubric. Use the matching service’s normalized topic keys for recurring scores below 70 and gains on previously weak topics. Keep the current spelling for display. A topic can improve and still be below 70. The threshold is a display default. Individual questions and model judgments may vary.

The [practice repository](../backend/app/repositories/interview_practice.py) chooses the weakest incomplete answer per normalized topic and checks outstanding tasks in visible draft and active roadmaps plus accepted interview exercises. Acceptance is serialized per owner. Decisions reference the exact interview and answer. Dismissal changes no scheduled tasks. Approved exercises can be completed and reopened from Learning without creating a fictitious JD or modifying the student's plan.

## Applications and Career Assistant

[0009_career](../backend/migrations/versions/0009_career_workspace.py) adds five tables after 0008 without changing prior rows. Applications belong to a student. Composite owner keys protect optional JD and tailored version references. The version must be ready, visible and match the supplied JD. A hidden link is omitted and file access still requires the existing quiz gate. Application events use an increasing revision and an owner-scoped request key. Conversations own chat runs. Messages reference an exact run, conversation and owner. Application reviews have a separate target on the same agent_runs table. Deleting either parent cascades to its own dependent rows. Downgrading drops these five tables and their contents.

### Application API

All paths below start at `/api/v1`. Use the existing authenticated cookie, allowed origin and X-CareerPilot header for writes. JSON writes include a UUID request_id. Cache controls and the Next.js allowlist apply. Foreign IDs return 404. Invalid input returns 422, stale state 409.

| Method and path | Behavior |
| --- | --- |
| GET, POST /applications | Read ten rows per page plus unfiltered owner totals, or create with company and role. Filter with q, company, role, status, applied_at and deadline (upcoming or overdue). Sort by priority, recent, deadline, applied or company. |
| GET /applications/summary and /applications/choices/{kind} | Dashboard totals and nearest upcoming deadline, or paged jobs and versions for linking. |
| GET, PATCH, DELETE /applications/{id} | Read, update with revision in JSON or permanently remove with revision in query after confirmation. |
| GET, POST /applications/{id}/events | Read oldest first in pages of 20 or append a milestone. A locked edit writes one event listing all changes, including previous and new status. |
| POST /applications/{id}/review and /accept | Review without changing application data. Approval requires run_id and the exact proposed action. An outdated review cannot overwrite a later revision. |

Interested, Preparing, Applied, Online Assessment, Interview, Offer and Rejected are validated stages. Direct moves and corrections are allowed. The last two stages are closed. The priority sort considers active deadlines, due actions, inactivity and assessment or interview stage. The [review rules](../backend/app/services/applications.py) also check scheduled rounds. Each event advances the last activity timestamp. See [D38–D40](decisions.md) for date windows and approval effects. No model is needed for this synchronous workflow.

### Career chat API

GET and POST `/career-chat/conversations` list 15 threads per page or create a thread. GET and DELETE `/career-chat/conversations/{id}` load the last 20 messages with an optional exclusive before cursor or erase that conversation. POST `/career-chat/conversations/{id}/messages` accepts a question of up to 500 characters. A retry supplies retry_of for the latest failed run and the same question with a fresh request_id. It preserves the submitted message. A network retry reuses the original request_id. HTTP 202 returns a Location for GET `/agent-runs/{id}`, which also exposes completed application reviews.

The [worker](../backend/app/agents/career.py) advances queued, retrieving, generating and completed or failed using guarded writes. The profile lock serializes admission. One active chat run per student, 20 starts per five minutes, two process slots, a 180 second workflow timeout, existing provider limits and four-minute interruption expiry bound local work. Polling stops after 120 checks, navigation or error. A native call can outlive its timeout. In-process workers do not resume after restart.

[Retrieval](../backend/app/repositories/career_sources.py) routes by question terms. A short follow-up can reuse the last question in this conversation. Structured facts come from scoped profile fields, application totals and priority records, events, saved jobs, visible completed matches and gaps, active tasks and completed interview summaries. Resume and approved study text share one query embedding but use separate authorized materialized candidate sets before exact pgvector ranking. PDF matches must overlap reviewed data. No new document library is assumed.

At most 14 excerpts and a conservative 2700-byte context allowance go into local selection. The model receives delimited untrusted text and selects a line number. Server code checks bounds, assembles cited comparisons, checks known conflicts and asks for clarification when evidence is insufficient. General practice tips use a separate constrained response without personal records. Chat has no mutation tools. Citations come from the server and are checked in batches at publication and on history reads, including document, chunk, version and page where applicable. Answers are historical snapshots. Visibility changes hide affected answers. Deleting an application does not erase independent chat summaries or user-authored questions.

## Evidence and retrieval

1. Validate ownership, MIME, signature, size and parsing limits before processing. Apply the malware policy where available. Keep the PDF private. Extract page text and locations, using OCR only for scans. Preserve raw extraction separately from normalized text and reviewed facts.
2. Validate structured extraction for contacts, education, skills, projects, experience, certifications and achievements. Link fields to source spans where practical. Require student review and confirmation. On failure mark `parse_failed`, explain supported input and offer replacement or manual entry.
3. Register documents. Clean repeated headers and footers where safe, split with overlap, attach owner, document, source type, page, section and chunk IDs. Embed and store in pgvector. Mark ready only after persistence. Keep the embedding dimension consistent and re-embed after model changes.
4. Determine scope from the session and task **before** similarity ranking. Tailoring uses only the selected resume, reviewed profile or approved corrections as proof. A JD supplies requirements. Other tasks may use owned JDs, notes, learning resources and career documents or explicitly approved shared references. Read structured profile, match, plan and application facts through scoped services.
5. Package relevant chunks with identifiers and source locations. Keep retrieved material separate from instructions. Validate every citation against accessible source content. Confidence is a signal only. Explain absent or conflicting evidence and request clarification. Use PostgreSQL records as the authority for account and transactional facts.

## Workflows and control

The Career Orchestrator selects a workflow and tracks its run. Begin with deterministic parsing and state transitions. Give each reasoning step a typed input, output, allowed tools and failure path. Validate outputs before display or storage. Use minimal IDs in checkpoints, reauthorize on resume and avoid copying private files into persistent graph state.

| Flow | Data and control |
| --- | --- |
| Intake and matching | Resume Parser/Extractor → reviewed facts. JD Analyzer → structured responsibilities, technical criteria, required/preferred skills, experience, education and keywords. Resume Retriever → evidence. Job Match / Skill Gap → classification and recommendations per requirement. Return incomplete extraction for correction. |
| Learning | Skill gaps + importance + prerequisites + stated time budget → Learning Planner → weekly plan and scheduled exercises or projects → student review → saved tasks and progress. Regenerate with approval. |
| Tailoring | LangGraph coordinates JD Analyzer → Resume Retriever → Skill Matching → Resume Writer → Resume Validator. Use job-specific wording, order and ATS-friendly formatting only when faithful. Check every claim, changed date, number, stack and credential. Remove or request correction of unsupported material and revalidate before creating a previewable immutable version. |
| Quiz | Quiz Generator consumes the final version, evidence map, JD and gap report. A deterministic service grades and authorizes. |
| Interview | Interview Coach uses resume, profile, JD and approved resources → question plan → text answer loop → rubric evaluation and suggested practice. Store history. Let the student turn weaknesses into tasks. |
| Application | Application Agent reads authorized records, dates and status history. Suggest priorities and follow-ups. The student decides on updates. |
| Career chat | Career Assistant routes intent to personal retrieval, approved reference material or an allowed tool. Return citations, state uncertainty and keep private history inspectable. Confirm important modifications. |

Transient tailoring state includes user, source, JD and snapshot IDs, requirements, evidence items, draft, validation report, result ID, current step, run state and safe error code. Persist only needed checkpoints. Timeouts mark runs failed or interrupted. Retrying the same request must not create a duplicate version.

## Quiz and download

- Draft → validate → read-only preview → quiz pending. Generating and invalid drafts cannot be exported. Explain the lock. Browser preview cannot prevent manual copying or screenshots.
- Ask exactly five unambiguous questions covering projects, actual technologies, JD alignment, gaps and ownership of rewritten claims or changes. The P7 single-answer format returns only question content, identifiers and options. Keep keys private.
- Authenticate, resolve the owned version and active quiz revision and validate one valid answer per question. Reject incomplete, duplicate, foreign or stale submissions. Reject client claims about score or pass status. Rate-limit and persist valid attempts. Return explanations. Allow unlimited retakes per P7.
- On 0–3 correct, create no unlock. On 4–5, persist the passing attempt and idempotent unlock together. Keep the evidence chain from user to version to quiz to passing attempt. See [all six outcomes](requirements-traceability.md#quiz-matrix).
- For every download verify session, ownership, requested version, matching pass, corresponding unlock, allowed format and existing private artifact. Stream only after checks. A quiz outage cannot grant access. Storage failure yields a safe retryable error without exposing a path or granting access.
- Editing or regenerating creates a fresh immutable version, new validation and new quiz. Never transfer a grant or use a mutable “latest” reference to resolve a pass.

## Configuration and operation

PDF §17 suggests the following possible configuration names. The local models do not require Supabase or hosted API keys. Active variables, including `API_INTERNAL_URL` and `SESSION_LIFETIME_SECONDS`, are in the [environment reference](../README.md#environment-variables).

| Boundary | Configuration names |
| --- | --- |
| Browser-visible | `NEXT_PUBLIC_API_BASE_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` |
| Server database, identity and storage | `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `STORAGE_BUCKET_PRIVATE` |
| Server model and operations | `LLM_API_KEY`, `EMBEDDING_MODEL`, `CHAT_MODEL`, `SECRET_KEY`, `CORS_ORIGINS`, `LOG_LEVEL` |

Keep privileged credentials in server environment or a secret manager. Use Docker for reproducibility, HTTPS, health checks, migrations, backups, error monitoring and redacted logs keyed by run IDs. Apply per-user limits, model token budgets, retrieval limits and timeouts. Define deletion for originals, parsed fields, embeddings, versions, evidence and exports before enabling destructive operations. See [deployment gates](implementation-roadmap.md#release-verification).
