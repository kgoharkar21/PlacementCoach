import Link from "next/link";
import { SessionExpiry } from "@/components/student-nav";
import { Session } from "@/components/interviews/session";
import { Results } from "@/components/interviews/results";
import { identifier, readPrivate } from "@/lib/resume-server";
import { link, stamp, reportPath } from "@/lib/learning";
import { type Feedback, type SessionView, kinds } from "@/lib/interviews";

export default async function Interview({ params }: PageProps<"/interviews/[id]">) {
  const url = "interviews/" + identifier((await params).id);
  const { data, expiresAt } = await readPrivate<SessionView>(url);
  const { run } = data;
  const feedback =
    run.status === "completed" ? (await readPrivate<Feedback>(url + "/feedback")).data : null;
  return (
    <div className="mx-auto max-w-4xl space-y-5 wrap-anywhere">
      <SessionExpiry expiresAt={expiresAt} />
      <Link prefetch={false} href="/interviews" className={link}>
        Interview history
      </Link>
      <header className="space-y-2">
        <h1 className="text-3xl font-bold">{run.role}</h1>
        <p className="font-semibold text-brand">
          {kinds[run.kind]} · {run.difficulty} · {stamp(run.created_at)}
        </p>
        {run.focus.length > 0 && <p>Focus · {run.focus.join(", ")}</p>}
        <p className="text-sm text-muted">
          {run.context_note}{" "}
          {run.match_id && (
            <Link prefetch={false} className={link} href={reportPath(run.match_id)}>
              View match and skill gaps
            </Link>
          )}
        </p>
      </header>
      {feedback ? (
        <Results feedback={feedback} run={run} />
      ) : (
        <Session key={[run.run_id, run.status, run.current_index].join("-")} initial={data} />
      )}
    </div>
  );
}
