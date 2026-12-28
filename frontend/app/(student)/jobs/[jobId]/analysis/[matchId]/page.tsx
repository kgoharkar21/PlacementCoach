import { identifier, readPrivate } from "@/lib/resume-server";
import { SessionExpiry } from "@/components/student-nav";
import { labels, stages, type Run, type Finding, type Detail } from "@/lib/jobs";
import { JobAction, Progress } from "@/components/jobs/actions";

const colors = {
  matched: "text-emerald-800 bg-emerald-50",
  partial: "text-amber-900 bg-amber-50",
  unverified: "text-slate-700 bg-slate-100",
  missing: "text-rose-900 bg-rose-50",
};
const categories = Object.keys(labels) as (keyof typeof labels)[];

function Result({ finding: f, run }: { finding: Finding; run: Run }) {
  const req = f.requirement;
  return (
    <article className="space-y-2 border-t border-line py-4 text-sm">
      <h3 className="font-semibold text-base">
        {req.id} · {req.text}
      </h3>
      <p className="capitalize text-muted">
        {req.category} · {req.importance} · {req.review}
      </p>
      <p>{f.explanation}</p>
      {f.confirmed_missing_at && <p>Confirmed {f.confirmed_missing_at.slice(0, 10)}</p>}
      <details className="rounded-xl bg-slate-50 p-3">
        <summary className="cursor-pointer font-semibold text-brand">
          Inspect evidence ({f.evidence.length})
        </summary>
        <p className="my-3 text-muted">Job description · {req.source}</p>
        {f.evidence.map((e) => (
          <div key={e.key} className="my-2 border-l-2 border-blue-200 pl-3">
            <p className="font-semibold">
              {e.entry || e.section.replaceAll("_", " ")} · {e.origin}
            </p>
            <p className="whitespace-pre-wrap">{e.text}</p>
            <p className="text-xs text-muted">{e.key}</p>
            {e.citation && (
              <p className="mt-2 text-xs text-muted">
                Original PDF · {run.filename} · Version {run.version_number}
                {e.citation.page_number && " · Page " + e.citation.page_number} ·{" "}
                {e.citation.section || e.section}
                <br />
                Document {e.citation.document_id}
                <br />
                Chunk {e.citation.chunk_id}
              </p>
            )}
          </div>
        ))}
        {!f.evidence.length && <p>No supporting fact verified.</p>}
      </details>
      {f.clarification_required && (
        <div className="flex flex-wrap gap-x-5 gap-y-2">
          <a
            className="font-semibold text-brand"
            href={"/resumes/" + run.resume_id + "/versions/" + run.resume_version_id}
          >
            Clarify resume and rerun
          </a>
          <JobAction id={run.job_id} run={run} requirement={req.id} />
        </div>
      )}
    </article>
  );
}

export default async function ReportPage({
  params,
}: PageProps<"/jobs/[jobId]/analysis/[matchId]">) {
  const ids = await params;
  const path = "jobs/" + identifier(ids.jobId);
  const { data, expiresAt } = await readPrivate<Detail>(
    path + "/matches/" + identifier(ids.matchId),
  );
  const { result, jd_snapshot: job, ...meta } = data;
  const run: Run = {
    id: meta.id,
    job_id: meta.job_id,
    revision: meta.revision,
    resume_id: meta.resume_id,
    resume_version_id: meta.resume_version_id,
    version_number: meta.version_number,
    filename: meta.filename,
    status: meta.status,
    error_code: meta.error_code,
    created_at: meta.created_at,
    completed_at: meta.completed_at,
    analysis_version: meta.analysis_version,
  };
  const evidence = new Map(
    result?.findings.flatMap((f) => f.evidence.map((e) => [e.key, e] as const)),
  );
  const overview = result?.overview;
  return (
    <div className="space-y-6 wrap-anywhere">
      <SessionExpiry expiresAt={expiresAt} />
      <a className="font-semibold text-sm text-brand" href={"/" + path}>
        ← Job and analysis history
      </a>
      <header className="space-y-2">
        <h1 className="text-3xl font-bold tracking-tight">
          {overview?.role || job.role || "Job analysis"}
        </h1>
        <p>{[overview?.company || job.company, job.location].filter(Boolean).join(" · ")}</p>
        <p className="text-sm text-muted">
          JD revision {job.revision} · {run.filename} · Version {run.version_number} ·{" "}
          <time className="whitespace-nowrap">{run.created_at.slice(0, 10)}</time>
        </p>
        {result && (
          <div className="flex flex-wrap items-center gap-4">
            <a className="primary" href={"/learning/reports/" + run.id}>
              Review skill gaps
            </a>
            <a className="text-sm font-semibold text-brand" href={"/resume-tailor?resume=" + run.resume_id + "&match=" + run.id}>
              Tailor this resume →
            </a>
          </div>
        )}
      </header>
      {!run.completed_at ? (
        <Progress run={run} />
      ) : !result ? (
        <section className="panel space-y-3">
          <h2 className="text-lg font-semibold">{stages[run.status]}</h2>
          <p role="alert">
            {run.status === "needs_review"
              ? "We couldn’t verify every requirement. Check the text below, separate duties from skills and use short, labeled lines."
              : "Analysis stopped. Check the confirmed resume, indexing and local providers, then try again."}{" "}
            ({run.error_code})
          </p>
          {Object.entries(meta.review_fields).map(([label, values]) => (
            <p key={label} className="text-sm">
              <strong className="capitalize">{label}</strong> · {values.join(" · ")}
            </p>
          ))}
          <a className="primary" href={"/" + path}>
            Review inputs and retry
          </a>
        </section>
      ) : null}
      <section className="panel space-y-3 text-sm">
        <h2 className="text-lg font-semibold">Job overview</h2>
        {overview && (
          <>
            <p>{overview.summary}</p>
            {[
              "Responsibilities",
              "Required skills",
              "Preferred skills",
              "Tools and technologies",
            ].map((label, i) => {
              const rows = overview.requirements.filter((r) =>
                i === 0
                  ? r.category === "responsibility"
                  : i === 3
                    ? r.category === "tool"
                    : ["skill", "technical", "tool"].includes(r.category) &&
                      r.importance === (i === 1 ? "required" : "preferred"),
              );
              return (
                <p key={label}>
                  <strong>{label}</strong> ·{" "}
                  {rows.map((r) => r.text).join(", ") || "None identified"}
                </p>
              );
            })}
            <p>
              <strong>Keywords</strong> · {overview.keywords.join(", ") || "None identified"}
            </p>
          </>
        )}
        <details open={run.status === "needs_review"}>
          <summary className="cursor-pointer font-semibold text-brand">
            Original job snapshot and sources
          </summary>
          <p className="my-3 whitespace-pre-wrap">{job.description_text}</p>
          <p>{job.source_url}</p>
          <p>
            Resume confirmed {meta.confirmed_at} ·{" "}
            {meta.profile_updated_at
              ? "Included profile from " + meta.profile_updated_at
              : "Profile excluded"}
          </p>
          <p>
            Version ID {run.resume_version_id} · Run {run.id}
          </p>
        </details>
      </section>
      {result && (
        <>
          <section
            className="grid grid-cols-2 gap-3 sm:grid-cols-4"
            aria-label="Requirement counts"
          >
            {categories.map((k) => (
              <a
                href={"#" + k}
                key={k}
                className={"rounded-2xl p-4 text-sm font-semibold " + colors[k]}
              >
                <span className="block text-2xl">
                  {result.findings.filter((f) => f.classification === k).length}
                </span>
                {labels[k]}
              </a>
            ))}
          </section>
          <p className="text-sm text-muted">
            These counts describe reviewed evidence. Check the interpretation against the original
            posting. They cannot predict hiring outcomes.
          </p>
          {categories.map((k) => {
            const rows = result.findings.filter((f) => f.classification === k);
            return (
              <section key={k} id={k} className="panel">
                <h2 className="mb-3 text-xl font-bold">{labels[k]}</h2>
                {rows.length ? (
                  rows.map((f) => <Result key={f.requirement.id} finding={f} run={run} />)
                ) : (
                  <p className="text-sm text-muted">No requirements in this group.</p>
                )}
              </section>
            );
          })}
          <section className="panel space-y-4">
            {["projects", "experience"].map((section) => {
              const entries = [...evidence.values()].filter((e) => e.section === section);
              return (
                <div key={section}>
                  <h2 className="text-lg font-semibold">Relevant {section}</h2>
                  {entries.length ? (
                    entries.map((e) => (
                      <p className="mt-2 text-sm" key={e.key}>
                        {e.entry && <strong>{e.entry} · </strong>}
                        {e.text}
                      </p>
                    ))
                  ) : (
                    <p className="text-sm text-muted">No supporting entries found.</p>
                  )}
                </div>
              );
            })}
          </section>
          <section className="panel space-y-3">
            <h2 className="text-lg font-semibold">Recommendations</h2>
            {result.findings.map((f) => (
              <p key={f.requirement.id} className="text-sm">
                <strong>{f.requirement.text}</strong> · {f.recommendation}
              </p>
            ))}
          </section>
        </>
      )}
    </div>
  );
}
