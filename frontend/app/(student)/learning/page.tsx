import { ArrowRight, BookOpen, ListChecks } from "lucide-react";
import { SessionExpiry } from "@/components/student-nav";
import { readPrivate } from "@/lib/resume-server";
import { type Listing, pageNumber } from "@/lib/jobs";
import {
  type Plan,
  type Source,
  sourceLabel,
  reportPath,
  planPath,
  link,
  stamp,
} from "@/lib/learning";

export const metadata = { title: "Learning roadmap | CareerPilot AI" };
export default async function Learning({ searchParams }: PageProps<"/learning">) {
  const params = await searchParams;
  const plans = params.tab === "plans";
  const page = pageNumber(params.page);
  const tab = plans ? "plans" : "reports";
  const { data, expiresAt } = await readPrivate<Listing<Plan | Source>>(
    "learning/" + tab + "?page=" + page,
  );
  const prefix = "/learning?tab=" + tab + "&page=";
  return (
    <div className="space-y-6 wrap-anywhere">
      <SessionExpiry expiresAt={expiresAt} />
      <header>
        <p className="mb-2 text-sm font-semibold text-brand">Learning roadmap</p>
        <h1 className="text-3xl font-bold">{plans ? "Your study plans" : "Skill gap analyzer"}</h1>
        <p className="mt-2 text-muted">
          {plans
            ? "Review drafts, continue your practice or revisit past work."
            : "Choose a saved match to review evidence and plan your practice."}
        </p>
      </header>
      <nav className="flex flex-wrap gap-3" aria-label="Learning">
        <a
          href="/learning"
          aria-current={!plans ? "page" : undefined}
          className={plans ? link : "primary"}
        >
          <ListChecks className="inline" size={18} /> Match reports
        </a>
        <a
          href="/learning?tab=plans"
          aria-current={plans ? "page" : undefined}
          className={plans ? "primary" : link}
        >
          <BookOpen className="inline" size={18} /> Saved plans
        </a>
        <a className={link} href="/learning/practice">Interview practice</a>
      </nav>
      <section className="panel divide-y divide-line">
        {!data.items.length && (
          <div className="space-y-3">
            <p>
              {page > 1
                ? "No more results."
                : plans
                  ? "You haven’t generated a plan yet."
                  : "No completed job matches yet."}
            </p>
            <a className={link} href={plans ? "/learning" : "/jobs"}>
              {plans ? "Choose a match report" : "Open Job Matcher"}
            </a>
          </div>
        )}
        {data.items.map((x) => (
          <a
            className="flex items-center justify-between gap-4 py-4 first:pt-0 last:pb-0 hover:text-brand"
            key={x.id}
            href={"preferences" in x ? planPath(x.id) : reportPath(x.id)}
          >
            <div>
              <h2 className="font-bold">
                {"preferences" in x ? x.preferences.goal : sourceLabel(x)}
              </h2>
              <p className="mt-1 text-sm text-muted">
                {"preferences" in x ? (
                  <>
                    <strong className="capitalize">
                      {x.stage === "ready" ? x.status : x.stage}
                    </strong>{" "}
                    · Target {x.preferences.target}
                  </>
                ) : (
                  <>
                    {x.filename} · Version {x.version_number}
                  </>
                )}{" "}
                · {stamp(x.created_at)} · {x.id.slice(0, 8)}
              </p>
            </div>
            <ArrowRight size={18} className="shrink-0 text-brand" />
          </a>
        ))}
      </section>
      <div className="flex gap-5">
        {page > 1 && (
          <a className={link} href={prefix + (page - 1)}>
            Previous page
          </a>
        )}
        {data.more && (
          <a className={link} href={prefix + (page + 1)}>
            Next page
          </a>
        )}
      </div>
    </div>
  );
}
