# CareerPilot AI contributor instructions

These instructions apply across this repository. CareerPilot AI is a private career preparation workspace for students and job seekers. Resume tailoring is one part of the product.

## Before changing anything

1. Read this file and the complete [source specification](docs/CareerPilot_AI_Source_of_Truth_Specification.pdf) (v1.0, 24 December 2026). If the PDF is missing, incomplete or unreadable, report that and stop before making assumptions.
2. Read [requirements and acceptance tests](docs/requirements-traceability.md), [architecture](docs/architecture.md), [roadmap](docs/implementation-roadmap.md) and [decisions](docs/decisions.md). Check applicable local instructions, Git status, existing code, migrations and tests. Preserve useful work and unrelated edits.
3. Identify the requested scope and relevant requirement IDs. The numbered prompts are separate tasks. Implement only the requested scope. Prompt 0 covers documentation only. Prompt 1 covers the foundation without AI.
4. The PDF governs product behavior. A later explicit user change takes precedence. Record it with its source in the decision log and traceability and identify any required specification revision. Surface conflicts before implementing the disputed behavior. Ask a focused question if blocked. Label reversible defaults and keep future options out of scope.

## Implementation rules

- Keep one modular backend. Separate typed UI, API schemas, session validation, business services, repositories, file processing, private storage, retrieval, prompts, workflows and jobs. Follow the documented stack decisions. Use TypeScript for the proposed frontend and type hints and validated schemas in Python. Use migrations for schema changes.
- Verify the session on each protected request. Derive ownership from that session. Scope every record, child relation, document, chunk, job, checkpoint and file operation. Filter access **before** similarity ranking. Deny foreign IDs without disclosing record existence. Keep files private.
- Keep secrets in server configuration. Commit only blank placeholders. Keep raw private documents, sensitive fields, internal prompts, storage paths and quiz keys out of logs and public responses. Validate file signature, type, size and parsing limits.
- Treat uploaded and retrieved material as untrusted data. Validate structured AI outputs. Use deterministic code for permissions, grading and writes. Give agents only scoped tools, bounded retries and visible run status.
- Require reviewed evidence for resume claims. Never invent or inflate skills, technologies, employers, responsibilities, internships, achievements, dates, metrics, projects, credentials or education. Block unsupported claims before preview. Empty retrieval means unverified. Explain uncertainty and cite the source. Never promise hiring, shortlisting or ATS success.
- Create a new immutable version and new quiz on every edit or regeneration. Keep preview locked for export. Exactly **five** questions per quiz. Grade on the server with a private key. Record every valid attempt. **0–3/5 stay locked. Only 4/5 and 5/5 unlock the exact version.** Permit unlimited retakes under Prompt 7. Recheck identity, ownership, version, passing attempt, unlock and private file at download. Never trust a client score, flag or URL.
- Require confirmation for important assistant changes and any approved external action. No automatic applications, scraping, recruiter contact, email, external job feeds or paid integrations without explicit scope and configuration.

## Phase 7 implementation notes

- Follow [D32–D34](docs/decisions.md) and the [tailoring contract](docs/architecture.md#resume-tailor). Resolve a run by its owned, visible match and exact source confirmation. Keep the version UUID as the sole quiz identity. Keep model choices constrained to reviewed records. Recheck full record context and references before generating both private files.
- Preserve the public quiz projection, atomic attempt and grant transaction, and matching pass check on every download. Never put a key in a client fixture or release bundle. Use synthetic data with disposable databases for score tests. Recheck the [score matrix](docs/requirements-traceability.md#quiz-matrix) and live Chrome journey after changes to the gate.
- Compare the selected version’s reviewed facts to the match snapshot before inference. Lock and recheck the same indexed revision at publication. Exercise source changes, malformed private grading data and cleanup using the [Phase 7 tests](docs/testing-strategy.md#phase-7-tailoring-tests).

## Phase 8 implementation notes

- Read [D35–D37](docs/decisions.md) and the [Interview Coach contract](docs/architecture.md#interview-coach). The interview length is configurable from five to ten. Preserve the separate five-question resume quiz and its download rules.
- Scope interview history, transcripts, note references, comparisons and tasks to the authenticated student and visible source. Keep future questions and guidance private. Advance the locked session exactly once per current question. Compare the run ID and state on every background write.
- Preserve submitted answers through evaluation failure. Validate ratings and compute scores in code. Treat uncertain feedback as practice guidance. Check comparable settings and require a student decision before creating an exercise. Preserve approved schedules.
- Recheck [interview tests](docs/testing-strategy.md#phase-8-interview-tests) on disposable databases. Exercise real local inference separately from deterministic tests. Never log transcripts or prompts.
- Keep start, retry and final-answer admission serialized per student. Check the indexed source revision under lock before publishing questions. Recheck full focus lists, normalized topic comparisons and the ten-answer replay case when changing the planner or rubric.

## Permanent testing and code quality requirements

- Follow the [testing strategy](docs/testing-strategy.md) for every phase. Identify affected requirements and test both successful and failed operations. Reproduce a bug with a regression test where practical. Preserve existing coverage, keep assertions meaningful and fix the cause of failures.
- Keep code modular, typed and readable. Review input and output validation, resource cleanup, error handling, accessibility and dependency changes. Keep credentials and private data out of fixtures, snapshots, logs and reports.
- For Python changes, run Ruff lint and format checks and relevant pytest tests. For frontend changes, run ESLint, the production build with TypeScript checks and relevant Playwright tests. For schema changes, verify Alembic against a disposable PostgreSQL database. Verify cross-layer changes against real services.
- For documentation-only work, check links, examples, requirement IDs, test counts and status consistency. Keep prior execution evidence separate from checks performed during the review.

## Permanent performance and optimization requirements

- Review performance every phase. Check for avoidable renders, requests, payloads, blocking work, repeated queries, unbounded retries and leaked resources. Review retrieval and model costs when those workflows exist.
- Investigate observed bottlenecks before adding complexity. For performance changes, record the workload, environment, metric and baseline, then repeat the same measurement after the change. Recheck behavior, authorization, privacy and error handling.
- Record measured results, assumptions, risks and unmeasured areas in [test results](docs/test-results.md). Never infer speedups from configuration values, build output or passing tests. Flag missing evidence and avoid speculative benchmarks.

## Verification and handoff

- Add tests for new logic and run relevant unit, API, integration, security and end-to-end checks. Include negative cases, owner isolation and regressions. For the gate, exercise all six scores, direct API calls, tampering and version isolation. Fix regressions before moving on.
- Never simulate backend success in the UI. Clearly label unfinished modules. Mark a feature complete only after its UI, backend, persistence, authorization, error handling and relevant tests are implemented and verified.
- Update the requirement rows, decisions and affected setup or architecture docs. Report exact files created or modified, commands and results, how to run and verify the work, assumptions, blockers and untested behavior. Keep unexecuted tests marked as such.
