# Decisions and unresolved questions

## Phase 10 decisions · 31 December 2026

The user's Phase 10 integration, hardening and deployment preparation request maps to PDF §16 phase 10 and pack P11. Carry the following deployment defaults into §§13–17 on revision. The original PDF, D18 trash policy, D26 evidence labels, D32–D34 quiz and D35–D40 interview, tracker and assistant rules remain in force.

| ID | Decision | Boundary |
| --- | --- | --- |
| D41 | Request §§2–5 and 10 retain Next.js, FastAPI, PostgreSQL 17 with pgvector, LangGraph, CPU MiniLM at 384 dimensions and Qwen2.5 1.5B Instruct Q4_K_M. Use one API process, a private persistent volume and a separate migration identity. | Staging template only. No public deployment, paid provider or new business module. Reassess process-local limits and task recovery before scaling. |
| D42 | Request §§3–6 authorizes startup checks, private readiness, structured request events, upload and request limits, and fixed-window admission. See [bounds](architecture.md#phase-10-operations). | Operational defaults can be revised after workload measurements. No change to valid quiz attempts or grants. Rate limits by email need complementary edge controls. |
| D43 | Request §§5, 8 and 11 requires a recovery rehearsal. Pair a consistent database archive with the stopped private file store, restore separately and invalidate restored sessions. | Production retention, permanent erasure, recovery objectives, hosting and the visual redesign remain open. Deployment requires separate approval. |
| D44 | 1 January 2027, Phase 10 request §§3–6 and 8. Use the dedicated staging database to reset unintended public and runtime grants, refuse migration credentials at API startup and correlate committed workflow stages with the initiating HTTP request. | The dedicated database and single-process admission are reversible operational choices. Do not apply the grant reset to a shared database. No new business behavior or change to the quiz. Carry these deployment defaults into PDF §§13–17 at revision. |

## Phase 9 decisions · 30 December 2026

| ID | Source and decision | Reversible defaults and limits |
| --- | --- | --- |
| D38 | The Phase 9 user request §§2–4 and 11 combines pack P9 and P10 under PDF §§6.8–6.9 and 16. Use manual records, the seven requested stages, linked visible jobs and ready versions. | Any stage may be corrected. Offer and Rejected close a record. Dates use UTC. Upcoming covers today through day seven, inactivity starts at fourteen days. Dates can be unknown before applying. |
| D39 | Phase 9 §§4, 6 and 8 requires an advisory Application Agent. Deterministic review produces one recommendation per active record and a run receipt. Recompute before accepting the exact action. | Acceptance replaces the action and clears its date after explicit notice. No integrations, external side effects, scheduled reminders or quiz changes. |
| D40 | Phase 9 §§5–8 requires inspectable private history. Use a bounded asynchronous retrieval and generation pipeline, Qwen selection, server composition and an owner-scoped run table. Earlier agents keep their domain run tables. | The previous question can clarify a follow-up. No hidden memory or shared knowledge base. Delete chat or tracker records and their children on confirmation. Separately saved summaries can remain. A withdrawn citation hides its answer. Production retention remains open. |

At the next specification revision clarify §§6.8–6.9, 9–10 and 18.1 with the seven statuses, approval behavior, run endpoints, scoped conversation deletion and the combined P9/P10 request. The PDF is unchanged.

[Specification v1.0](CareerPilot_AI_Source_of_Truth_Specification.pdf) · 24 December 2026 · Prompt 0 review

The PDF defines the product. P0–P11 refer to the numbered tasks in the supplied implementation prompt pack. Task-specific instructions below are recorded separately from the original baseline. The original review selected no provider or deployment.

## Phase 8 decisions · 28 December 2026

| ID | Decision and source | Consequences |
| --- | --- | --- |
| D35 | Phase 8 request §§2–6 clarifies PDF §§6.7 and 16. Include project practice, optional profile-only practice and 5–10 questions. | Default to five as a reversible setting. A selected completed report fixes the JD and original version. Profile-only practice may use explicitly reviewed skills. No change to the P7 quiz. |
| D36 | Phase 8 §§7–11 require interpretable feedback and comparable history. | Use five equally weighted dimensions tailored to each category. Treat uncertain judgments as guidance. Keep generation and evaluation separate with a durable answer loop. Compare identical configurations and rubric versions. Mark topics below 70 for practice as a reversible display choice. Validate this threshold with learners. |
| D37 | Phase 8 §9 includes profile-only practice. P6 plans require an actual match, time budget and approval. | Keep interview exercises in a separate Learning list, check existing tasks before acceptance and preserve all scheduled plans. Add these defaults and the APIs to PDF §§6.7, 9–10 and 18.1 at revision. |

**29 December 2026 · Phase 8 review.** The supplied text Interview Coach request confirms D35–D37 and adds detail to PDF §6.7. A full set of five focus topics can share the last question with a JD criterion. General role examples are exercises only. They do not establish job requirements. For §§11 and 17 of the request, admit one active planning or evaluation run per student across creation, final submission and retry. A busy response leaves the question open. Reuse the selected match and lock its reviewed, indexed revision before publication. These are local implementation defaults. Carry them and the practice-only scoring explanation into the next PDF revision. The source PDF and quiz policy are unchanged.

**Evaluation revision · 29 December 2026.** The live contrast check for request §§7 and 10 found that the initial model format assigned zero to both example answers. Use an evidence-first evaluation with explicit rating anchors and version it as `coach-v2`. Keep weights and uncertainty labels, save the actual version on completion, and exclude earlier versions from comparisons. This local correction needs broader validation before deployment.

## Phase 7 decisions · 26 December 2026

| ID | Decision and source | Consequences |
| --- | --- | --- |
| D32 | User Phase 7 §§3–7, 9–10 and 13 clarify D06 and D08. Bind an immutable version to its own quiz, owner and selected saved report. Group numbers by report as a reversible product default. | Edit section order or inclusion, or regenerate. Each action starts another locked version. Correct factual material at the original and rematch. Allow retakes after passing and retain historical grants while sources are visible. A later failure never creates or revokes a grant. Confirm retention before deployment. Update PDF §§9, 11–12 to show this grouping and both authorization checks. |
| D33 | User Phase 7 §§4–5 and 8 require local structured generation and exactly five single-answer MCQs. Use one extractive template and four options per question. | Reuse P5 snapshots, validated links and the existing model adapters. Limit generation to 110 blocks and 36,000 field characters. Fail safely when support, valid choices or renderable glyphs are insufficient. Review factual quality and coverage with representative resumes before broad use. Carry template and review limits into PDF §§6.5–8 and 12. |
| D34 | Phase 7 §§8–13 require unlimited retakes, server grading and both private formats. Reversible local limits are 30 new attempts per version per rolling minute, 5 MiB per format and 30 PDF pages. | Eagerly render and verify both files before publication. Store only private UUID references and hashes on the server. Gate each request by version, valid grant and passing attempt. Reflect the implemented [routes and schema](architecture.md#tailoring-api) in PDF §§9–13. No change to the source PDF. |

**28 December 2026 review of D32–D34.** The supplied Phase 7 request confirms single-answer MCQs, unlimited retakes and private PDF and DOCX delivery. Reuse the same questions and shuffled option order on a retake. Choose new question and option IDs for every new version. Treat the original confirmation and index timestamp as the publication boundary. A changed index requires retry after indexing. Include these implementation details in the next revision of §§6.5–6.6, 9–13 and 18.1. No change to the passing threshold or the source PDF.

## Phase 6 decisions · 26 December 2026

| ID | Decision and source | Consequences |
| --- | --- | --- |
| D29 | The user’s Phase 6 request §§1–3 and 17–18 follows D01 pack order and D26. P6 implements PDF §6.4 and AC-05. | Keep P5 reports immutable. P6 answers are separate, timestamped self-reports. Preserve uncertain results. Exclude credentials, experience duration and education from automatic practice tasks. Update PDF §§16 and 19 in the next revision. |
| D30 | Phase 6 §§4–5 and 7–11 require reviewed plans and explicit regeneration. Reversible defaults are daily minutes, UTC calendar dates, a 180-day horizon, 48 distinct topics and 100 task rows per plan. | Persist a private draft and use its ID for polling. Confirm a new draft against the latest nonfailed plan. Approving that replacement archives older ready plans for the same report. Archived tasks retain progress. Reopening clears the current completion timestamp. No task event ledger or automatic purge. Document defaults and routes in PDF §§6.4, 9–10. |
| D31 | Phase 6 §§5–6 and 9 retain D22–D25. Use constrained Qwen choices and deterministic [planning rules](architecture.md#learning-roadmap). | Allow expressly approved private study text through the shared pgvector index. Keep resumes out of study retrieval and all retrieved text out of the planner prompt. Citations establish source membership only. No external library, shared catalogue, new models or paid services. Document the study source and ranking defaults in the next specification revision. |

## Phase 5 decisions · 25 December 2026

| ID | Decision and source | Consequences |
| --- | --- | --- |
| D26 | The user's Phase 5 request §§5–6 resolves D05 and supersedes the conflicting missing definition in PDF §19. Follow §§6.3 and 14.1. | A miss stays unverified. Use explicit student confirmation as the only missing path in this implementation. A confirmation creates a new report. Use counts. Update §19 in the next specification revision. |
| D27 | Phase 5 §§2–4 and 7 require the existing private stack and a bounded LangGraph job workflow. P5 maps to PDF §16 phase 3. | Add LangGraph locally, keep D22–D25 and use no hosted tracing. The job match row doubles as run record. The graph calls Qwen once for line labels and rebuilds requirements from source spans. Document the P5 order and run-specific routes in the next revision. |
| D28 | Reversible implementation choices for Phase 5 §§2, 4 and 8–10. | Keep reviewed JD text only after temporary private PDF import. Use restorable job trash. Hide reports while either source is trashed. Pin confirmed resume fields and only explicitly opted-in profile skills and education. Keep earlier snapshots after edits. Review permanent retention, erasure, quotas and worker recovery before deployment. |

## Phase 4 decisions · 25 December 2026

| ID | Decision and source | Consequences |
| --- | --- | --- |
| D22 | The Phase 4 request explicitly selects PostgreSQL with [pgvector](https://github.com/pgvector/pgvector). Retain the existing PG17 cluster and use exact search over owner-filtered candidates. | The embedded Windows distribution lacks vector.control. Development uses a digest-pinned [community PG17 build](https://github.com/andreiramani/pgvector_pgsql_windows) of extension 1.0.0. Verify the distribution independently for production. No separate store, ANN index or paid database. |
| D23 | The user approved downloads and local MiniLM-L6-v2 embeddings at 384 dimensions and Qwen2.5 1.5B for grounded answers. Use CPU ONNX and quantized GGUF inference. | Keep private text on the machine. Optional weights live under ignored `.local/models`. Require an explicit re-index after changing vector spaces. A model change needs adapter validation, fresh evaluation and approval. External APIs remain disabled. |
| D24 | Use confirmed active resume versions and original page evidence only. Preserve D18 for both trash levels. Make answering extractive and validate quotes and accessible source IDs after inference. | Users can retrieve original claims that differ from corrections. This is evidence of what the PDF says, not verification of the underlying facts. Corrections, account facts and future source types are separate. |
| D25 | Use durable registry status, bounded local background work and an owner-specific recovery command. Start with 600 characters, 80 overlap, tokenizer cap and 0.38 cosine floor. | The floor was calibrated on synthetic examples. Treat it as a local default. Retest for new data or metrics. No distributed job system or UI change. |

### Provider comparison

| Embedding option | Fit and trade-offs |
| --- | --- |
| [MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) · chosen | Apache 2.0. CPU capable, 384 dimensions, approximately 90 MB ONNX weights. Suits short semantic spans. Tokenization and pooling are local. No per-token fee. See the measured misses in [results](test-results.md#phase-4-results). |
| [BGE-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5) | MIT, 384 dimensions. Small English retrieval alternative for local CPU inference. Would require its own preprocessing, threshold validation and re-embedding despite equal width. No per-token API fee. No local comparison run. |
| [OpenAI text-embedding-3-small](https://developers.openai.com/api/docs/models/text-embedding-3-small) | Hosted, [1536 dimensions by default](https://platform.openai.com/docs/guides/embeddings). Listed standard price $0.02 per million tokens at review. Simple API and no local inference hardware. Network availability, terms, data handling and billing apply. No quality measurement here. |

| Answer option | Fit and trade-offs |
| --- | --- |
| [Qwen2.5 1.5B Instruct GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) · chosen | Apache 2.0. Q4_K_M weights about 1.12 GB plus runtime and context memory. Local CPU with [llama-cpp-python](https://github.com/abetlen/llama-cpp-python), constrained JSON and backend source selection. No network dependency after setup. Latency and wheel compatibility depend on hardware. Small models can select merely related evidence. |
| [GPT-4.1 mini](https://developers.openai.com/api/docs/models/gpt-4.1-mini) | Hosted structured outputs with standard listed input/output prices of $0.40/$1.60 per million tokens at review. Requires API credentials, network, quota management and approval to transmit evidence. Would still require the same citation checks. No hosted reliability or latency benchmark. |

## Phase 3 decisions · 24 December 2026

| ID | Decision and source | Consequences |
| --- | --- | --- |
| D18 | The user approved keeping deleted items in private, restorable trash without automatic purge until retention is approved. Replacement always preserves prior versions. This clarifies D07. | Hide content and previews immediately on subsequent reads. Restore parents from trash and individual versions from history. The final active version moves with its parent. Keep original bytes, evidence, corrections and confirmation. Permanent erasure, backup retention and handling future derived data remain open. Add the interim policy to the next specification revision. |
| D19 | P3 requires a reversible development storage adapter. No cloud provider is approved. Use private local disk, UUID keys, protected streaming and no public links. See [OWASP file upload guidance](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html). | Monitor retained space. Configure non-synced storage, restrictive host permissions and coordinated backups before handling personal data. Production storage, scanning, quotas and crash reconciliation need operational decisions. |
| D20 | Use synchronous, concurrency-limited pypdf processing and a provider-independent rules parser because no extraction provider is approved. See [pypdf extraction considerations](https://pypdf.readthedocs.io/en/stable/user/extract-text.html). | Development defaults are 5 MiB, 20 pages, 120000 characters and a 10-second PDF worker deadline. Review every suggestion. Low text stays flagged even with manual edits. OCR, model calls and retrieval remain out of scope. |
| D21 | P3 version-specific review supersedes the illustrative parent PATCH in PDF §10. The source PDF, its pages and successful automatic extraction stay unchanged. | Keep the latest corrected snapshot per uploaded version with distinct confirmation time. No correction audit history. Number replacements under a parent lock. A retry only reprocesses failed field extraction. |

## Phase 2 decisions · 24 December 2026

| ID | Decision and source | Consequences |
| --- | --- | --- |
| D14 | The user explicitly approved FastAPI Users with local PostgreSQL sessions after reviewing Supabase Auth, FastAPI Users and Better Auth. This resolves identity selection in D04. | No external account or provider secrets. We operate credentials and sessions locally. Supabase Auth was a proposed default. Better Auth would add a Next.js identity integration. Storage selection remains open. |
| D15 | Use the provider's SQLAlchemy database strategy and cookie transport with a digest-only token adapter. See [FastAPI Users sessions](https://fastapi-users.github.io/fastapi-users/latest/configuration/authentication/strategies/database/) and [password handling](https://fastapi-users.github.io/fastapi-users/latest/configuration/password-hash/). | Server-side revocation and an absolute one-day default lifetime. Use asyncpg for the asynchronous account path and keep psycopg for migrations and existing health checks. Reassess dependency support before production because the [provider project](https://github.com/fastapi-users/fastapi-users) is in maintenance mode. |
| D16 | Use a same-origin Next.js write handler with allowlisted routes, an explicit origin check and custom request header in FastAPI. See [OWASP CSRF guidance](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html). | The Secure, HttpOnly cookie is never sent in a JSON payload. Password policy, timeout, phone format and the 1900–2100 graduation-year bounds are reversible defaults. No email or recovery sender has been configured. |
| D17 | Adopt the Phase 2 page names and the authenticated `/profile/me` contract. First login opens a skippable profile form. Completion uses ten equally weighted fields and excludes phone. | Email is read-only and comes from the identity. The dashboard lists eight unavailable tools. The wider profile, settings and future reporting requirements remain tracked. |

## Phase 1 decisions

The separate Phase 1 request corresponds to pack P1 and PDF §16 phase 0. The decisions here supersede earlier open items only for the foundation.

| ID | Choice and rationale | Boundary |
| --- | --- | --- |
| D09 | The Phase 1 request specifies Next.js, React, TypeScript, Tailwind, Python, FastAPI, Pydantic and PostgreSQL. Use App Router and direct browser fetch so CORS and failures are visible. | A public status page is the only application UI. No identity provider or production hosting selection. |
| D10 | PostgreSQL 17 with psycopg 3, SQLAlchemy 2 and Alembic. A synchronous route uses a pooled engine in FastAPI's thread pool. A no-op initial revision verifies migrations without product tables. | No extensions, vector schema or hosted database commitment. Review database roles and timeout needs before adding workloads. |
| D11 | Use Compose for a portable local service. Docker was unavailable on this Windows x64 machine, so a helper starts an isolated PostgreSQL 17.12 cluster using locally installed binaries, loopback and password authentication. | Both paths use the same generated settings. Run only one. The local bootstrap role is for development. Avoid syncing live database files or secrets. |
| D12 | One liveness endpoint runs a database query on every check. HTTP 200 means the API responded. The database field carries the query result. | A readiness check must inspect both fields. There is no synthetic healthy fallback. |
| D13 | pytest and FastAPI TestClient exercise real database access. Playwright verifies browser integration and network failure. Use ESLint 9 for the installed React lint plugin's peer range and Ruff for Python. | ESLint 9 carries an upstream support warning. Revisit when the plugin supports a newer major. A GitHub Actions workflow is provided but has not been executed remotely. |

## Rules that must survive implementation

- Each student controls a private workspace. Enforce ownership at the service, data and file boundaries. Use separate, approved scope for shared resources.
- Resume generation uses one selected existing resume, one analyzed job description (JD) and supported profile facts or approved corrections. Every claim needs evidence. Missing JD requirements belong in the gap report. Preserve the original facts.
- Exactly five questions, server scoring, 4/5 or 5/5 to unlock. A lower score cannot create an unlock. An edit or regeneration always starts locked with its own quiz. See [the access rules](architecture.md#quiz-and-download).
- External actions are outside the initial workflow. Suggestions leave decisions with the student. The platform cannot guarantee hiring outcomes.

## Differences that affect implementation

| ID | Sources and tension | Effect on the next relevant task |
| --- | --- | --- |
| D01 | PDF §16 places JD matching before full RAG, and tailoring and quiz before learning. P4 precedes P5 and P6 precedes P7. P3 already requests ingestion preparation. | Preserve both sequences in the [roadmap](implementation-roadmap.md). For a named task follow its scope. For an unnumbered build confirm the order before the schedules diverge. A deterministic match can use relational facts before vector search. |
| D02 | PDF §2 calls the Career Assistant a recommended baseline. §§1, 6.9, 15 (AC-17), 16 and 20 include it. P10 explicitly requests it and secure history, where §6.9 allows history. | Track assistant and private, inspectable history as P10 deliverables. Keep the Company Research Agent separate and deferred. |
| D03 | PDF §§12.4 and 18.1 leave unlimited retakes provisional. P7 explicitly permits them. §13 requires rate limiting. | Allow unlimited retakes with feedback. See D32–D34 for question reuse and the rolling limit. |
| D04 | PDF §§5 and 16 recommend LangGraph and PostgreSQL. P1 requests PostgreSQL connectivity. P7 requires LangGraph for tailoring. P2 and P4 refer to approved providers although the PDF lists defaults. | Use PostgreSQL for P1 and LangGraph for P7. D14 records Phase 2 identity approval. D22–D23 record Phase 4 vector and local provider decisions. |
| D05 | PDF §6.3 and §14.1 say a retrieval miss is unverified. §19 also describes missing as no supporting evidence. P5 gives three evidence levels while AC-04 requires four labels. | Preserve all four labels. Resolved by the explicit Phase 5 request in D26. |
| D06 | PDF §9 models each tailored row as a version but also mentions uniqueness of (tailored_resume_id, version). §§6.6 and 11.3 refer to current version and retained old unlocks. §12.6 shows only an unlock lookup. | Pin every relationship to one immutable row. See D32 for the local grouping and historical download policy. Preserve old associations. Always check a matching pass and unlock, even though the sample omits the explicit pass lookup. |
| D07 | PDF §10 suggests a subset of operations, including a PDF example. §§3 and 11 show PDF and DOCX downloads. P3 and P9 also require replacement or deletion. | Plan both export formats behind the same gate. PDF-first refers to source uploads. Add missing operation contracts during the relevant task. See D18 for reversible deletion. |
| D08 | PDF §12.5 returns the result of the current attempt as download state. §§9 and 11 describe persistent version unlocks. | See D32 for retakes after passing. Never let a failed attempt create a grant. Keep attempt results separate from authorization. |

### Evidence mapping for D05 and D26

| P5 evidence level | Report label | Test |
| --- | --- | --- |
| Confirmed | Matched | Reviewed evidence covers the requirement. |
| Needs clarification | Partial | Evidence establishes only part of the requirement. Show which part. |
| Needs clarification or inconclusive search | Unverified | Ambiguous, conflicting or incomplete material, including a search with no relevant hits. |
| Student-confirmed gap | Missing | The owner explicitly confirms a partial or unverified requirement is currently unmet. |

A gap records a time-specific self-report. Unverified is inconclusive. Explain each label with references or a reason. Any optional percentage needs a documented denominator, weights and treatment of unresolved items. Never interpret it as hiring probability.

## Recommended defaults, pending implementation

| Area | Starting point and rationale | Still open |
| --- | --- | --- |
| Web and API | Next.js, React, TypeScript, Tailwind CSS and form validation. Python, FastAPI and Pydantic for typed contracts. One modular backend and worker. | Package versions, data-fetch pattern, ORM, migration runner, job runner and checkpoint strategy. |
| Storage | Private Supabase Storage remains a candidate. Identity is resolved separately in D14. | Final storage provider, permanent retention and erasure. See D18–D19 for local behavior. |
| Retrieval and models | See D22–D25 for local pgvector, embeddings and answers. | Production scale, broader evaluation, external knowledge scope and future providers. |
| Resume and quiz | One ATS-friendly template and five single-answer multiple-choice questions with deterministic grading. | D32–D34 cover local defaults. Review template, question quality and production retention. Free text needs a rubric, evaluation and appeal safeguards first. |
| Inputs and privacy | Start with PDF source resumes and manually pasted JDs. Flag scans for replacement. Retain raw text privately alongside structured corrections. | Production limits, malware checks, OCR approval, optional JD file, source DOCX, profile history, retention and deletion across files, vectors, derived versions, evidence, conversations and backups. |
| Planning and practice | Use stated availability. Text mock interviews first. Dashboard deadlines and manual application updates. | Long-term learning preferences, rubric calibration, exact status transitions, notification permissions and connected model settings. |
| Operations | Docker Compose locally. Candidate hosts are Vercel for web, Render or similar for API and worker, managed PostgreSQL with pgvector including Supabase. | Hosting, cost, region, limits, backups, monitoring, rate limits and recovery targets. Verify before deployment. No paid service selected. |

## Deferred scope

PDF §§8.5, 16.2 and 18 exclude automatic submissions, recruiter messaging, job-board integration or scraping, email/push reminders, calendar sync, company research, voice/video and speech evaluation, native mobile, browser extensions, admin analytics, placement-cell and organization workspaces from the initial build. Hybrid search, reranking, query rewriting and knowledge graphs are later options. Do not add live openings or external research without an approved source. Optional streaming, timer and additional templates are outside the required acceptance path.

## Change history

| Date | Record |
| --- | --- |
| 2026-12-24 | Prompt 0 captured PDF v1.0 and the prompt-specific differences above. No change to the source document or implementation. |
| 2026-12-24 | Phase 1 implemented the local foundation under D09–D13. The original PDF remains unchanged. Phase 2 awaits explicit approval. |
| 2026-12-24 | Phase 2 implemented the approved local identity provider, requested profile fields and initial authenticated dashboard. |
| 2026-12-24 | Phase 3 adds private source management, deterministic extraction and reversible trash under D18–D21. |
| 2026-12-25 | The user authorized Phase 4, pgvector and local model downloads. D22–D25 resolve the retrieval provider question. At that milestone Phase 5 awaited approval. |
| 2026-12-25 | The user requested P5. D26–D28 cover matching and clarify the missing definition. At that milestone Phase 6 was deferred. |
| 2026-12-26 | The user requested P6. D29–D31 cover learning. At that milestone P7 awaited approval. |
| 2026-12-26 | The user requested P7. D32–D34 cover the tailored resume and quiz. At that milestone P8 awaited authorization. |
| 2026-12-28 | The user requested Phase 8 text interviews. D35–D37 cover source selection, rubric and optional exercises. Phase 9 was deferred at that milestone. |
| 2026-12-30 | The user requested both the tracker and Career Assistant for Phase 9. D38–D40 record the scope and defaults. Production hardening and redesign were deferred at this milestone. |
| 2026-12-31 | Phase 10 authorizes local release verification and staging preparation under D41–D43. No public deployment or redesign. |
