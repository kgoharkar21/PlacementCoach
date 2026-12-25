import Link from "next/link";
import { readPrivate, readResume } from "@/lib/resume-server";
import type { Library } from "@/lib/resumes";
import type { StudentProfile } from "@/lib/student";
import { reportPath, stages, type Job, type Run, type Listing } from "@/lib/jobs";
import { SessionExpiry } from "@/components/student-nav";
import { Editor } from "./editor";
import { JobAction } from "./actions";

export async function Workspace({ id, page = 1 }: { id?: string; page?: number }) {
  const [library, profile, current, history] = await Promise.all([
    readResume<Library>(""),
    readPrivate<StudentProfile & { updated_at: string }>("profile/me"),
    id ? readPrivate<Job>("jobs/" + id) : null,
    id ? readPrivate<Listing<Run>>("jobs/" + id + "/matches?page=" + page) : null,
  ]);
  return (
    <div className="space-y-6 wrap-anywhere">
      <SessionExpiry expiresAt={library.expiresAt} />
      <Link prefetch={false} className="text-sm font-semibold text-brand" href="/jobs">
        ← Job Matcher
      </Link>
      <header className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-3xl font-bold tracking-tight">
          {current
            ? (current.data.role || "Saved job") + " · Revision " + current.data.revision
            : "Add job description"}
        </h1>
        {id && <JobAction id={id} />}
      </header>
      {history && (
        <section className="panel space-y-3" id="history">
          <h2 className="text-lg font-semibold">Analysis history</h2>
          {!history.data.items.length && (
            <p className="text-sm text-muted">
              No visible analyses. Reports for trashed sources reappear after restoration.
            </p>
          )}
          {history.data.items.map((r) => (
            <a
              key={r.id}
              className="flex flex-wrap justify-between gap-1 border-t border-line pt-3 text-sm"
              href={reportPath(r)}
            >
              <span className="font-semibold text-brand">
                {stages[r.status]} · {r.filename} · Version {r.version_number}
              </span>
              <span>
                JD {r.revision} · {r.created_at.slice(0, 19).replace("T", " ")} UTC
                {r.analysis_version.endsWith("confirmation") ? " · Confirmation" : ""}
              </span>
            </a>
          ))}
          <div className="flex justify-between font-semibold text-brand">
            {page > 1 && <a href={"?page=" + (page - 1)}>Previous reports</a>}
            {history.data.more && <a href={"?page=" + (page + 1)}>More reports</a>}
          </div>
        </section>
      )}
      <Editor
        initial={current?.data}
        library={library.data}
        profile={{
          degree: profile.data.degree,
          branch: profile.data.branch,
          technical_skills: profile.data.technical_skills,
          updated_at: profile.data.updated_at,
        }}
      />
    </div>
  );
}
