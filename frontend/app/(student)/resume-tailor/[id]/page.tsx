import Link from "next/link";
import { SessionExpiry } from "@/components/student-nav";
import { Progress, Revise } from "@/components/tailor/generate";
import { Gate } from "@/components/tailor/gate";
import { identifier, readPrivate } from "@/lib/resume-server";
import { labels } from "@/lib/jobs";
import { target, report, stamp, link, type Preview, type Run } from "@/lib/tailor";

export const metadata = { title: "Review tailored resume | CareerPilot AI" };

export default async function Version({ params }: PageProps<"/resume-tailor/[id]">) {
  const id = identifier((await params).id);
  const path = "resume-tailors/" + id;
  const { data: run, expiresAt } = await readPrivate<Run>(path + "/status");
  const preview =
    run.stage === "ready" ? (await readPrivate<Preview>(path + "/preview")).data : null;
  return (
    <div className="space-y-5 wrap-anywhere">
      <SessionExpiry expiresAt={expiresAt} />
      <Link prefetch={false} href="/resume-tailor" className={link}>
        ← All tailored versions
      </Link>
      {preview ? <Review preview={preview} /> : <Progress initial={run} />}
    </div>
  );
}

function Review({ preview }: { preview: Preview }) {
  const { run, content } = preview;
  const { source } = run;
  const { blocks, highlights } = content;
  const start = blocks.findIndex((b) => b.section !== "Contact");
  return (
    <>
      <header className="space-y-2">
        <p className="text-sm font-semibold text-brand">Ready · Version {run.number}</p>
        <h1 className="text-3xl font-bold tracking-tight">{target(source)}</h1>
        <p className="text-sm text-muted">
          {source.filename} · Original v{source.version_number} · JD revision {source.revision} ·{" "}
          <a className={link} href={report(source)}>
            View match report
          </a>
        </p>
      </header>
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1fr)_21rem]">
        <div className="min-w-0 space-y-5">
          <section className="panel space-y-3">
            <h2 className="font-semibold text-emerald-800">
              {content.supported} claims verified against reviewed details
            </h2>
            <ul className="list-disc space-y-1 pl-5 text-sm">
              {content.changes.map((c) => (
                <li key={c}>{c}</li>
              ))}
            </ul>
            <details>
              <summary className={link}>Inspect supporting evidence</summary>
              <p className="my-3 text-sm text-muted">
                Original v{source.version_number} confirmed {stamp(content.confirmed_at)}.{" "}
                {content.profile_updated_at &&
                  "Profile snapshot " + stamp(content.profile_updated_at) + "."}{" "}
                Verification checks consistency with your records.{" "}
                <Link
                  className={link}
                  prefetch={false}
                  href={`/resumes/${source.resume_id}/versions/${source.resume_version_id}`}
                >
                  Review original
                </Link>
              </p>
              {blocks.map((b) => (
                <section key={b.claims[0].key} className="mt-3 text-sm">
                  <h3 className="font-bold">{b.section}</h3>
                  {b.claims.map((c) => (
                    <div className="my-2 border-l-2 border-blue-200 pl-3" key={c.key}>
                      <p>{c.text}</p>
                      <p className="text-xs text-muted">
                        {c.origin} · {c.key}
                        {c.pages.length > 0 && " · Page " + c.pages.join(", ")}
                        {c.requirements.length > 0 && " · " + c.requirements.join(", ")}
                      </p>
                    </div>
                  ))}
                </section>
              ))}
              {highlights.map((h) => (
                <p className="mt-2 text-sm" key={h.keys.join()}>
                  {h.lead} uses {h.keys.join(", ")}
                </p>
              ))}
            </details>
            <details>
              <summary className={link}>Review job alignment</summary>
              <p className="my-3 text-sm text-muted">
                The saved report compares the job with the full source, including any sections you
                chose to omit here.
              </p>
              {content.requirements.map((r) => (
                <p className="my-2 text-sm" key={r.id}>
                  {r.id} · {r.text} — <strong>{labels[r.classification]}</strong>
                </p>
              ))}
            </details>
          </section>
          <article
            aria-label="Resume preview"
            className="panel text-[15px] leading-relaxed sm:p-10"
          >
            {blocks.map(({ section, claims }, i) => (
              <div key={claims[0].key}>
                {i === start &&
                  highlights.map((h) => (
                    <p key={h.keys.join()} className="mt-3 text-sm">
                      <strong>{h.lead}</strong> — {h.text}
                    </p>
                  ))}
                {section !== "Contact" && section !== blocks[i - 1]?.section && (
                  <h2 className="mt-6 mb-2 border-b border-line pb-1 text-lg font-bold text-blue-900">
                    {section}
                  </h2>
                )}
                {section === "Skills" ? (
                  <p>{claims.map((c) => c.text).join(", ")}</p>
                ) : section === "Contact" ? (
                  <>
                    {claims[0].key === "full_name" && (
                      <p className="mb-1 text-2xl font-bold">{claims[0].text}</p>
                    )}
                    <p className="text-sm text-muted">
                      {claims
                        .filter((c) => c.key !== "full_name")
                        .map((c) => c.text)
                        .join(" / ")}
                    </p>
                  </>
                ) : (
                  claims.map((c, j) => (
                    <p key={c.key} className={!j && claims.length > 1 ? "mt-3 font-semibold" : ""}>
                      {c.label && c.label + " — "}
                      {c.text}
                    </p>
                  ))
                )}
              </div>
            ))}
          </article>
        </div>
        <aside className="min-w-0 space-y-5">
          <Gate key={run.id} run={run} initial={preview.unlocked} />
          <Revise key={"edit-" + run.id} run={run} sections={blocks.map((b) => b.section)} />
        </aside>
      </div>
    </>
  );
}
