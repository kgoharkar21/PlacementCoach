import Link from "next/link";
import { SessionExpiry } from "@/components/student-nav";
import { Start } from "@/components/tailor/generate";
import { identifier, readPrivate, readResume } from "@/lib/resume-server";
import { pageNumber, type Listing } from "@/lib/jobs";
import type { Library } from "@/lib/resumes";
import { link, target, stages, stamp, type Source, type Entry } from "@/lib/tailor";

export const metadata = { title: "AI Resume Tailor | CareerPilot AI" };

function Pages({ page, more, url }: { page: number; more: boolean; url: string }) {
  return (
    <div className="flex gap-5">
      {page > 1 && (
        <a href={url + (page - 1)} className={link}>
          ← Previous
        </a>
      )}
      {more && (
        <a href={url + (page + 1)} className={link}>
          Next →
        </a>
      )}
    </div>
  );
}

export default async function Tailor({ searchParams }: PageProps<"/resume-tailor">) {
  const q = await searchParams;
  const rid = q.resume ? identifier(q.resume) : "",
    match = q.match ? identifier(q.match) : "";
  const page = pageNumber(q.page),
    historyPage = pageNumber(q.versions);
  const [{ data: history, expiresAt }, library, reports] = await Promise.all([
    readPrivate<Listing<Entry>>("resume-tailors?page=" + historyPage),
    !rid ? readResume<Library>("?page=" + page) : null,
    rid
      ? readPrivate<Listing<Source>>(
          "resume-tailors/sources/" + rid + "?page=" + page + (match ? "&match=" + match : ""),
        )
      : null,
  ]);
  return (
    <div className="space-y-6 wrap-anywhere">
      <SessionExpiry expiresAt={expiresAt} />
      <header className="space-y-2">
        <h1 className="text-3xl font-bold tracking-tight">AI Resume Tailor</h1>
        <p className="text-muted">
          Build a job-specific version from your reviewed details. Your original stays unchanged.
        </p>
      </header>
      <section className="panel space-y-4">
        {library && (
          <>
            <h2 className="text-lg font-semibold">Choose an original resume</h2>
            {library.data.items.map(({ id, latest, version_count }) => (
              <a
                className="flex items-center justify-between gap-4 rounded-xl border border-line p-4 hover:border-brand"
                key={id}
                href={"?resume=" + id}
              >
                <span>
                  <strong>{latest.filename}</strong>
                  <span className="mt-1 block text-sm text-muted">
                    {version_count} {version_count === 1 ? "version" : "versions"} · Latest upload{" "}
                    {stamp(latest.uploaded_at)}
                  </span>
                </span>
                <span className={link}>Choose →</span>
              </a>
            ))}
            {!library.data.items.length && (
              <p>
                No resumes here yet.{" "}
                <Link prefetch={false} href="/resumes/upload" className={link}>
                  Upload a resume
                </Link>
              </p>
            )}
            <Pages
              page={page}
              more={library.data.page_size * page < library.data.total}
              url="?page="
            />
          </>
        )}
        {reports && (
          <>
            <Link prefetch={false} href="/resume-tailor" className={link}>
              ← Choose another resume
            </Link>
            <h2 className="text-lg font-semibold">Choose a saved job match</h2>
            <p className="text-sm text-muted">
              Each report uses the exact resume version and profile details reviewed for that job.
              Run Job Matcher again after changing your details.
            </p>
            {reports.data.items.length ? (
              <Start sources={reports.data.items} />
            ) : (
              <p>
                No completed matches here.{" "}
                <Link prefetch={false} href="/jobs" className={link}>
                  Open Job Matcher
                </Link>
              </p>
            )}
            {match ? (
              <a className={link} href={"?resume=" + rid}>
                See all matches for this resume
              </a>
            ) : (
              <Pages page={page} more={reports.data.more} url={"?resume=" + rid + "&page="} />
            )}
          </>
        )}
      </section>
      <section className="panel space-y-4">
        <h2 id="versions" className="text-lg font-semibold">
          Your tailored versions
        </h2>
        {history.items.length === 0 && (
          <p className="text-sm text-muted">
            Your versions and generation progress will appear here.
          </p>
        )}
        {history.items.map((r) => (
          <a
            key={r.id}
            className="flex flex-wrap items-center justify-between gap-2 border-t border-line pt-4 hover:text-brand"
            href={"/resume-tailor/" + r.id}
          >
            <span>
              <strong>
                {target(r.source)}
                {r.number ? " · Version " + r.number : ""}
              </strong>
              <span className="block text-sm text-muted">
                {r.source.filename} v{r.source.version_number} · JD revision {r.source.revision} ·{" "}
                {stamp(r.created_at)}
              </span>
            </span>
            <span className={link}>{stages[r.stage]} →</span>
          </a>
        ))}
        <Pages page={historyPage} more={history.more} url="?versions=" />
      </section>
    </div>
  );
}
