import Link from "next/link";
import { BriefcaseBusiness, Plus } from "lucide-react";
import { readPrivate } from "@/lib/resume-server";
import { pageNumber, reportPath, stages, type Listing, type Summary } from "@/lib/jobs";
import { SessionExpiry } from "@/components/student-nav";
import { JobAction } from "@/components/jobs/actions";

export const metadata = { title: "Job Matcher | CareerPilot AI" };
export default async function Jobs({ searchParams }: PageProps<"/jobs">) {
  const params = await searchParams;
  const page = pageNumber(params.page),
    trash = params.trash === "true";
  const url = (n: number) => "?page=" + n + "&trash=" + trash;
  const { data, expiresAt } = await readPrivate<Listing<Summary>>("jobs" + url(page));
  return (
    <div className="space-y-6 wrap-anywhere">
      <SessionExpiry expiresAt={expiresAt} />
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">
            {trash ? "Deleted jobs" : "Job Matcher"}
          </h1>
          <p className="mt-2 text-sm text-muted">
            {trash
              ? "Restore a job to see its saved analyses."
              : "Compare a job description with the evidence in a reviewed resume."}
          </p>
        </div>
        {!trash && (
          <Link prefetch={false} className="primary" href="/jobs/new">
            <Plus size={18} />
            Add job description
          </Link>
        )}
      </header>
      <div className="flex justify-between text-sm font-semibold">
        <h2>{trash ? "Private trash" : "Saved jobs"}</h2>
        <a className="text-brand" href={trash ? "/jobs" : "/jobs?trash=true"}>
          {trash ? "Back to jobs" : "Trash"}
        </a>
      </div>
      {!data.items.length && (
        <div className="panel text-center">
          <BriefcaseBusiness className="mx-auto my-4 text-brand" size={32} />
          <h2 className="mb-3 text-lg font-semibold">
            {page > 1 ? "No more jobs" : trash ? "Trash is empty" : "No saved jobs yet"}
          </h2>
        </div>
      )}
      <ul className="space-y-4">
        {data.items.map((j) => (
          <li key={j.id} className="panel flex flex-wrap items-center justify-between gap-4">
            <div className="min-w-0 space-y-1">
              <h2 className="text-lg font-semibold">{j.role || "Untitled job"}</h2>
              <p>{[j.company, j.location].filter(Boolean).join(" · ")}</p>
              <p className="text-sm text-muted">
                Saved {j.created_at.slice(0, 10)} · Revision {j.revision}
              </p>
              {!trash &&
                (j.latest ? (
                  <a className="block text-sm text-brand" href={reportPath(j.latest)}>
                    {stages[j.latest.status]} · {j.latest.filename} · Version{" "}
                    {j.latest.version_number} · JD {j.latest.revision}
                  </a>
                ) : (
                  <p className="text-sm text-muted">No analysis yet</p>
                ))}
            </div>
            {trash ? (
              <JobAction id={j.id} restore />
            ) : (
              <a className="text-sm font-semibold text-brand" href={"/jobs/" + j.id}>
                View and analyze →
              </a>
            )}
          </li>
        ))}
      </ul>
      <nav aria-label="Jobs" className="flex justify-between font-semibold text-brand">
        {page > 1 && <a href={url(page - 1)}>Previous</a>}
        {data.more && <a href={url(page + 1)}>Next</a>}
      </nav>
    </div>
  );
}
