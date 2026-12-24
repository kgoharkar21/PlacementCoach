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

## Verification and handoff

- Add tests for new logic and run relevant unit, API, integration, security and end-to-end checks. Include negative cases, owner isolation and regressions. For the gate, exercise all six scores, direct API calls, tampering and version isolation. Fix regressions before moving on.
- Never simulate backend success in the UI. Clearly label unfinished modules. Mark a feature complete only after its UI, backend, persistence, authorization, error handling and relevant tests are implemented and verified.
- Update the requirement rows, decisions and affected setup or architecture docs. Report exact files created or modified, commands and results, how to run and verify the work, assumptions, blockers and untested behavior. Keep unexecuted tests marked as such.
