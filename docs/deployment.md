# Private staging runbook

Use an isolated Linux x86-64 host with Docker Engine, the Compose plugin, a trusted HTTPS reverse proxy, encrypted persistent storage and synthetic accounts. A hosting provider is optional. Keep staging private. Check [release evidence](test-results.md#phase-10-results) before treating any step as verified. Never connect this stack to development volumes or production credentials.

## Prepare

1. Use the reviewed source tree, including both Dockerfiles, both Docker ignore files, migrations and [Compose definition](../infra/compose.staging.yml). Build contexts exclude local configuration, tests, personal files and weights. Record the exact source revision, package versions, base image digests and built image IDs for each deployment. Pin reviewed image digests before production. The current base tags and transitive Python dependencies can change.
2. Prepare and verify the [approved CPU models](../README.md#local-retrieval-models) on a trusted machine. Mount only `tokenizer.json`, `model.onnx` and `qwen.gguf` from the verified directory. Grant read access to UID 10001. The API reads these files at `/srv/.local/models`. No inference service, tracing account or external provider key is required.
3. In an access-controlled directory outside the repo, prepare a mode 0600 copy of [the example](../infra/.env.example). Use a secret manager or independently generated random 32-byte values encoded as 64 lowercase hexadecimal characters for `POSTGRES_PASSWORD` and `RUNTIME_PASSWORD`. Set `WEB_ORIGIN` to the exact private HTTPS origin without a path or trailing slash and `MODEL_DIR` to the absolute model directory. Keep Docker administration restricted. Process environments and rendered Compose output can expose credentials. Use `config -q` only. Check the calling shell for overrides.
4. In [the environment reference](../README.md#environment-variables), review all defaults. Compose supplies `APP_ENV=staging`, HTTPS CORS, separate DB URLs, local providers, private storage at `/srv/private` and server-only `API_INTERNAL_URL=http://api:8000`. The Docker build uses `BUILD_STANDALONE=1`, no public API variable, and disables Next telemetry. Do not set client credentials. Use the same API environment validation in production after release approval.

Run from the repo root in Bash. Replace the example settings path with the protected file. Stop at any failure.

```bash
set -euo pipefail
stack=(docker compose --env-file /secure/pilot/staging.env -f infra/compose.staging.yml)
"${stack[@]}" config -q
"${stack[@]}" build --pull
"${stack[@]}" up -d --wait --wait-timeout 420
"${stack[@]}" ps -a
curl -fsS http://127.0.0.1:3100/api/v1/health
"${stack[@]}" exec -T api python -c "import urllib.request as u; print(u.urlopen('http://127.0.0.1:8000/api/v1/ready',timeout=8).read().decode())"
```

PostgreSQL 17 with pgvector starts first. The one-shot migration service must exit zero. The dedicated cluster bootstrap user `pilot_owner` is privileged. Never share this role with the API. The migrator checks the configuration and takes a PostgreSQL advisory lock, applies Alembic through `0009_career`, checks drift and sets runtime grants in one transaction. A lock conflict, failed migration, inconsistent schema or role error blocks startup. Inspect the revision and privileges offline before retry. An existing data volume retains the bootstrap password until rotated in PostgreSQL. Coordinate password rotation with a maintenance window and a fresh API process.

The unprivileged API runs one Uvicorn process with in-process FastAPI tasks and LangGraph. Startup must pass real MiniLM and Qwen inference. Readiness must report ready for database, storage, embedding and llm. The browser-facing health endpoint checks database connectivity only. Model file checks after startup cannot detect all inference failures. No database or API port is published. Next listens through loopback port 3100. Terminate TLS on the same host, restrict the hostname, forward Host and the real Origin unchanged, and preserve the session cookie, content length and X-CareerPilot header. Redirect HTTP to HTTPS. Disable caching and body logging. Reject unexpected hosts, throttle by client at the trusted edge, limit header and body read times and allow the default 5 MiB PDF plus 8192 bytes of multipart overhead. Never expose private volumes or forward the API directly. Check the certificate and Secure cookie on the configured hostname. Run the [full acceptance path](implementation-roadmap.md#release-verification) through HTTPS before allowing other users.

## Operate

The deployment migration is intentionally restricted to a dedicated `pilot` database. It revokes database privileges from PUBLIC and the runtime user, grants runtime CONNECT, removes public and runtime schema creation, then resets table grants. It restricts updates of existing identity rows to the last login and password hash. Check [PostgreSQL privileges](https://www.postgresql.org/docs/17/ddl-priv.html) before provisioning any additional operator role. Do not mount owner credentials in the API. A deployed API refuses the `pilot_owner` username and the migration-only `RUNTIME_PASSWORD` environment variable. Review the effective privileges of any alternative runtime login separately.

To follow a request, match the response header to `request_id` in the HTTP event and the associated `job_run`, `learning_run`, `tailor_run`, `interview_run`, `application_review_run` or `career_run` events. Use `run_id` to follow subsequent stages. An interview has separate planning and evaluation runs. An HTTP 202 only confirms admission. Check the authenticated status record if the event stream stops. Test log access, alert delivery and retention before cutover.

- Collect the JSON payload on the API log stream. Uvicorn can prefix each line. Search by the server-issued X-Request-ID. Review method, route template, response status, elapsed milliseconds and failure flag. Duration includes background work and streaming. Use owner-authenticated status endpoints for workflow progress and safe error codes. Career run events carry the run UUID. Restrict logs, rotate them, set retention and review the [OWASP logging guidance](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html). Avoid raw paths, queries, cookies, prompts, file contents, SQL data and exception dumps at every layer.
- Alert on failed readiness, repeated 5xx or throttling, failed or interrupted runs, rising queue times, low disk, missing backups and failed restores. Check API and database connectivity separately. Check mount access and model integrity before restarting a failed provider. Use the existing owner-specific reindex command after incompatible index changes. Never replay a write with a new request ID just because the HTTP response was lost.
- Drain requests and verify no active work before restarting. In-process work does not survive a crash. Wait for lease expiry, then use the owner's status and retry controls. Preserve saved interview answers. Inspect incomplete file handoffs against database references privately. Do not purge trash or unknown objects automatically. Run only one API process until admission limits and task coordination are shared.
- The application role still has access to multiple owners. Database grants limit operations, while session-scoped queries and same-owner constraints enforce student isolation. Review row-level security, runtime privileges, dependency provenance, storage quotas, abuse controls, malware containment, expired session cleanup and restoration objectives before production.

## Paired backup and rollback

Quiesce the web and API services and all writers first. Use a trusted, encrypted backup destination outside the workspace and a fresh directory per backup. Preserve the matching release, database major version, vector extension version and model checksums. PostgreSQL [custom archives](https://www.postgresql.org/docs/17/app-pgdump.html) do not include cluster roles or the private file volume. Retain the pair with matching timestamps and verify integrity after transport.

```bash
umask 077
backup=$(mktemp -d /secure/backups/pilot.XXXXXXXX)
"${stack[@]}" stop web api
"${stack[@]}" exec -T db pg_dump -U pilot_owner -d pilot -Fc > "$backup/data.dump"
"${stack[@]}" run --rm --no-deps -T api tar -C /srv/private -cf - . > "$backup/private.tar"
(cd "$backup" && sha256sum data.dump private.tar > SHA256SUMS)
"${stack[@]}" up -d --wait --wait-timeout 420
```

For a rehearsal, restore only a trusted archive on a separate clean host or isolated project with its own settings, blank volumes and free port 3100. Keep external traffic disabled. Use the matching build. The [restore tool](https://www.postgresql.org/docs/17/app-pgrestore.html) can execute database code. Check archive provenance and inspect tar entries before extraction. Do not restore over a live cluster.

```bash
restore=(docker compose -p pilot-rehearsal --env-file /secure/pilot/rehearsal.env -f infra/compose.staging.yml)
(cd "$backup" && sha256sum -c SHA256SUMS)
"${restore[@]}" build
"${restore[@]}" up -d --wait db
"${restore[@]}" exec -T db pg_restore -U pilot_owner -d pilot --exit-on-error --single-transaction --no-owner --no-privileges < "$backup/data.dump"
"${restore[@]}" run --rm --no-deps -T api tar -C /srv/private -xf - < "$backup/private.tar"
"${restore[@]}" exec -T db psql -v ON_ERROR_STOP=1 -U pilot_owner -d pilot -c 'DELETE FROM auth_sessions'
"${restore[@]}" up -d --wait --wait-timeout 420
```

Recheck readiness, fresh login, original PDF, indexed citation, correct authorized exports, denied regenerated exports, saved progress, interview, conversation and application summary. Validate the [volume recovery procedure](https://docs.docker.com/engine/storage/volumes/) on the target runtime. For upgrades take the pair first, keep traffic stopped during migration and repeat acceptance checks before cutover. For rollback restore the pre-upgrade pair with its matching prior release into new volumes and switch traffic only after verification. Do not downgrade populated databases in place. Downgrades discard records, revision 0006 guards retained study material and Alembic cannot restore file bytes. Keep old volumes intact. Never use `down -v` for a routine stop.
