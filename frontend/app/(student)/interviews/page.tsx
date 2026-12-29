import Link from "next/link";
import { ArrowRight, MessagesSquare } from "lucide-react";
import { SessionExpiry } from "@/components/student-nav";
import { readPrivate } from "@/lib/resume-server";
import { type Listing, pageNumber } from "@/lib/jobs";
import { stamp, link } from "@/lib/learning";
import { type Run, kinds, path } from "@/lib/interviews";

export const metadata = { title: "Interview Coach | CareerPilot AI" };
export default async function Interviews({ searchParams }: PageProps<"/interviews">) {
  const p = await searchParams,
    page = pageNumber(p.page);
  const filters = new URLSearchParams();
  if (typeof p.kind === "string" && Object.hasOwn(kinds, p.kind)) filters.set("kind", p.kind);
  if (typeof p.role === "string" && p.role.trim()) filters.set("role", p.role.trim().slice(0, 120));
  if (
    typeof p.day === "string" &&
    /^[1-9]\d{3}-\d\d-\d\d$/.test(p.day) &&
    Number.isFinite(Date.parse(p.day)) &&
    new Date(p.day).toISOString().startsWith(p.day)
  )
    filters.set("day", p.day);
  const url = (n: number) => "?page=" + n + "&" + filters.toString();
  const [{ data, expiresAt }, { data: stats }] = await Promise.all([
    readPrivate<Listing<Run>>("interviews" + url(page)),
    readPrivate<{ active: number; total: number; completed: number }>("interviews/stats"),
  ]);
  return (
    <div className="space-y-6 wrap-anywhere">
      <SessionExpiry expiresAt={expiresAt} />
      <header className="flex flex-wrap items-center justify-between gap-5">
        <div>
          <p className="mb-2 text-sm font-semibold text-brand">Text practice</p>
          <h1 className="text-3xl font-bold">Interview Coach</h1>
          <p className="mt-2 text-muted">
            Practice one question at a time and get AI feedback on your answers.
          </p>
        </div>
        <Link prefetch={false} href="/interviews/new" className="primary">
          <MessagesSquare size={18} />
          New interview
        </Link>
      </header>
      <div className="flex flex-wrap items-center gap-5 rounded-2xl bg-blue-50 p-5 text-sm">
        <span>
          <strong>{stats.total}</strong> sessions
        </span>
        <span>
          <strong>{stats.active}</strong> in progress
        </span>
        <span>
          <strong>{stats.completed}</strong> completed
        </span>
        <Link prefetch={false} className={link + " sm:ml-auto"} href="/learning/practice">
          Interview practice tasks
        </Link>
      </div>
      {!stats.completed && (
        <p>
          No completed interviews yet. Finish a session to review your answers and track weak
          topics.
        </p>
      )}
      <section className="panel space-y-5">
        <h2 className="text-xl font-bold">Interview history</h2>
        <form className="flex flex-wrap items-end gap-3">
          <label className="field-label min-w-0 grow">
            Role
            <input
              className="field"
              name="role"
              maxLength={120}
              defaultValue={filters.get("role") || ""}
            />
          </label>
          <label className="field-label grow">
            Interview type
            <select name="kind" className="field" defaultValue={filters.get("kind") || ""}>
              <option value="">All types</option>
              {Object.entries(kinds).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </label>
          <label className="field-label grow">
            Date (UTC)
            <input
              type="date"
              name="day"
              className="field"
              defaultValue={filters.get("day") || ""}
            />
          </label>
          <button className="primary">Filter</button>
          <Link prefetch={false} className={link + " py-3"} href="/interviews">
            Clear
          </Link>
        </form>
        {!data.items.length && (
          <p>
            {stats.total
              ? "No sessions match this page."
              : "Start your first interview to see it here."}
          </p>
        )}
        <ul className="divide-y divide-line">
          {data.items.map((r) => (
            <li key={r.id}>
              <Link
                prefetch={false}
                href={path(r.id)}
                className="flex flex-wrap items-center justify-between gap-3 py-4 hover:text-brand"
              >
                <div>
                  <h3 className="font-semibold">{r.role}</h3>
                  <p className="mt-1 text-sm text-muted">
                    {kinds[r.kind]} · {r.difficulty} · {stamp(r.created_at)}
                  </p>
                </div>
                <span className="flex items-center gap-2 text-sm font-semibold text-brand">
                  {r.status === "in_progress"
                    ? "Resume · " + r.current_index + "/" + r.count
                    : r.status}
                  {r.score !== null && " · " + r.score + "/100"}
                  <ArrowRight size={16} />
                </span>
              </Link>
            </li>
          ))}
        </ul>
        <nav className="flex gap-5" aria-label="History pages">
          {page > 1 && (
            <Link prefetch={false} className={link} href={url(page - 1)}>
              Previous page
            </Link>
          )}
          {data.more && (
            <Link prefetch={false} className={link} href={url(page + 1)}>
              Next page
            </Link>
          )}
        </nav>
      </section>
    </div>
  );
}
