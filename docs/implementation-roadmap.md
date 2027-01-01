# Implementation roadmap

[PDF v1.0](CareerPilot_AI_Source_of_Truth_Specification.pdf) §§15–17 and 20 · [Requirements](requirements-traceability.md) · [Architecture](architecture.md) · [Decision log](decisions.md)

**Current milestone — Phase 10 integration and release preparation.** The [local review](test-results.md#phase-10-results) covers F01–F27, S01–S07 and AC-01–AC-18. See [D41–D44](decisions.md) and the [deployment runbook](deployment.md). The local student journey and paired native recovery passed. Image execution, private HTTPS staging acceptance and operational sign-off remain open. No public launch or redesign.

**Phase 9 applications and career chat.** The user combined pack P9 and P10. F24–F27 cover application CRUD, activity, agent review and acceptance, cited private chat and inspectable history. See [the contract](architecture.md#applications-and-career-assistant), [decisions](decisions.md), [changed files](requirements-traceability.md#phase-9-files) and [observed checks](test-results.md#phase-9-results). Deployment and production hardening were deferred at that milestone.

**Phase 8 Interview Coach.** F22–F23 and AC-15 cover text practice, stored answers, feedback, comparable history and opt-in Learning exercises. The 29 December review includes competing runs, indexed source changes and ten-question replay. See [the contract](architecture.md#interview-coach), [D35–D37](decisions.md), [changed files](requirements-traceability.md#phase-8-files) and [local checks](test-results.md#phase-8-results).

**Previous milestone — Phase 7 Resume Tailor and quiz (P7, PDF phases 5 and 6).** F15–F21 use the selected P5 match, reviewed evidence and private storage. See [the implementation](architecture.md#resume-tailor), [D32–D34](decisions.md) and [local verification](test-results.md#phase-7-results).

## Sequence and dependencies

The PDF recommends a first end-to-end path through sign-in, one uploaded resume, one pasted JD and a basic evidence-backed report. Start with deterministic steps. Add orchestration when the transitions, authorization checks and failure cases are understood. Each phase below includes the relevant UI, backend, persistence, permissions, error handling and tests.

| PDF phase | Pack task | Requirements | Exit evidence |
| --- | --- | --- | --- |
| 0 · Foundation | P1 | F01, S02, S05 | Inspect existing work. Document stack choices. Set up frontend, backend, environment examples, scripts, ignores, local DB with Compose, migrations, lint and basic CI. Show both startup commands, working landing page, UI-to-API health request and a real PostgreSQL connection. No AI implementation. |
| 1 · Identity | P2 | F02–F04, S01, S04 | Registration, session, onboarding, dashboard, profile edits and logout work on desktop and mobile. Unauthenticated and second-user checks fail safely. |
| 2 · Resume library | P3 | F05–F08 | Upload privately, extract, review, correct, confirm and retrieve an owned resume. Verify multi-source handling and failures. Preserve originals and restore trashed parents and versions under D18. Retain owner, page and evidence metadata. P4 consumes the original page text. |
| 3 · JD and match | P5 | F10–F12 | Save a pasted JD, correct extraction and compare against reviewed facts. Show all requirements with supporting evidence or reasons, priority gaps and next steps. |
| 4 · Shared retrieval | P4, P3 overlap | F08–F09, S03–S05 | Persist vectors, filter before search, validate references and evaluate retrieval quality. Prove isolation, including malicious document text. Local resume retrieval verified. P5 uses exact-version retrieval. |
| 5 · Tailoring | P7, first part | F15–F18 | Run the scoped LangGraph workflow. Validate every claim and create a version with traceable facts. Show a private locked preview. Deny all exports before a pass. |
| 6 · Quiz gate | P7, second part | F19–F21 | Validate five questions and server-only grading. Exercise all six scores, unlimited retries, direct downloads, forged state, old attempts and regeneration. Grant access only to the matching owner and version. |
| 7 · Roadmap | P6 | F13–F14 | Review, edit and accept a plan derived from the report and time budget. Persist progress and require approval to regenerate. |
| 8 · Interview | P8 | F22–F23 | Complete a text session and inspect saved answers, rubric-based feedback, improvement over attempts and proposed learning tasks. |
| 9 · Applications and assistant | P9, P10 | F24–F27 | Track applications, filters and events. Review suggestions without external action. Verify grounded chat, private history, citations, missing-evidence handling and confirmations. |
| 10 · Production readiness | P11 | F01–F27, S01–S07 | Integrate and test every module on staging. Review security, operational readiness, documentation, unresolved issues and all acceptance results. |

**Sequencing difference (D01).** The table retains the PDF order. The pack builds shared RAG before matching and learning before tailoring. Both require reviewed input before generation, a match before a gap-based plan and a validated version before its quiz. If following individually requested prompts, P3 prepares ingestion, P4 verifies the shared pipeline, P5 consumes it, P6 builds learning and P7 covers both tailoring and the gate. An unnumbered build still needs an order decision before the first divergence.

## Decision points and risks

| When | Resolve or verify | Failure to prevent |
| --- | --- | --- |
| P1–P2 | Document provider defaults, migration tooling, session validation, database permissions and private storage boundary. | Mistaking a recommendation for approval or allowing one student to access another's data. |
| P3–P4 | D18–D25 cover retention, scope and local models. Reassess permanent retention and limits before production. Test correction, re-indexing and deletion. | Stale evidence, surviving private chunks or untrusted instructions influencing tools. |
| P5–P6 | D26 fixes the four labels and counts. D29–D31 cover planning inputs, approval, priorities and study material. | Unsupported claims about ability, hiring odds or study time. |
| P7 | D32–D34 define version identity, historical grants, retakes and insufficient evidence. Review template quality and storage recovery before deployment. | Fabrication, unstable quiz keys, accidental grants and copied entitlements. |
| P8 | D35–D37 fix the local defaults. Review answer quality, scoring calibration and CPU latency before release. | Misleading advice, incomparable scores and duplicate tasks. |
| P9–P10 | Validate rubrics, authorized tools, conversation scope and confirmation behavior. | Misleading feedback, data leakage or unapproved updates. |
| P11 | Check deployment limits, backup recovery, rate and token budgets, redaction and user deletion. | Production data loss, uncontrolled cost or exposure of personal information. |

## Release verification

1. **Unit and quality tests.** Cover normalization, extraction schemas, skill labels, claim validation and scoring. Evaluate representative documents, citation support, quiz correctness and feedback with recorded datasets, methods and observed limitations.
2. **API and integration.** Exercise auth, ownership, upload, analysis, task updates, quiz, download and application events. Use actual database migrations, storage, ingestion, vector filtering and graph state transitions. Test retries and recovery.
3. **Security and failure cases.** Use two independent users and an anonymous client. Check guessed URLs, foreign IDs, secrets, answer keys, forged scores, stale unlocks, injection, malformed files, timeouts, missing evidence, unavailable grading and storage failures. Review least privilege and sensitive logging.
4. **End to end.** Sign in → review upload → paste JD → match → tailor → preview → fail quiz → deny direct download → retake → pass → download → regenerate → verify locked again. Include plan, interview, tracker and assistant flows. Verify mobile and keyboard operation.
5. **Staging.** Build Docker environments, configure protected credentials and allowed origins, exercise production migrations, private storage, backup and restore, deploy web/API/worker, verify HTTPS, health, logs and error monitoring. Record deployment and recovery steps.
6. **Handoff.** Require passing AC-01 through AC-18 and relevant security and regression tests before production. Update the README, environment reference, deployment guide and traceability. Report file changes, commands, test outcomes, known issues and unfinished items. Do not substitute fake responses for working integrations.

The [quiz matrix](requirements-traceability.md#quiz-matrix) and the [acceptance index](requirements-traceability.md#acceptance-index) are the reference for recording verification. AC-01 through AC-18 have local fixture evidence. See the [Phase 9 results](test-results.md#phase-9-results) for the precise scope. Staging and production verification remain open.
