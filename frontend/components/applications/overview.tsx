"use client";
import Link from "next/link";
import { useState } from "react";
import { Plus, ArrowUpRight, Search } from "lucide-react";
import { statuses, root, type Overview } from "@/lib/applications";
import { useResource, Status, Pages } from "./shared";

export function Tracker() {
  const [page, go] = useState(1);
  const [filters, setFilters] = useState("");
  const { data, notice } = useResource<Overview>(
    root + "?page=" + page + filters,
  );
  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">
            Application Tracker
          </h1>
          <p className="mt-2 text-muted">
            Track deadlines and open an application for next steps.
          </p>
        </div>
        <Link prefetch={false} className="primary" href="/applications/new">
          <Plus size={17} />
          Add application
        </Link>
      </header>
      {data && (
        <section
          aria-label="All applications"
          className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3"
        >
          {(
            [
              ["Total", "total"],
              ["Active", "active"],
              ["Interviews", "interviews"],
              ["Offers", "offers"],
              ["Rejected", "rejected"],
              ["Due in 7 days", "upcoming"],
              ["Overdue", "overdue"],
            ] as const
          ).map(([label, key]) => (
            <div
              key={key}
              className="rounded-2xl border border-line bg-white p-4"
            >
              <span className="text-xs font-semibold text-muted">{label}</span>
              <strong
                className={
                  "mt-1 block text-2xl " +
                  (key === "overdue"
                    ? "text-rose-800"
                    : key === "active"
                      ? "text-brand"
                      : "")
                }
              >
                {data.summary[key]}
              </strong>
            </div>
          ))}
        </section>
      )}
      <form
        className="panel grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
        onReset={() => {
          setFilters("");
          go(1);
        }}
        onSubmit={(e) => {
          e.preventDefault();
          const params = new URLSearchParams();
          new FormData(e.currentTarget).forEach((v, k) => {
            if (String(v).trim()) params.set(k, String(v).trim());
          });
          setFilters("&" + params.toString());
          go(1);
        }}
      >
        {["Search", "Company", "Role"].map((label, i) => (
          <label key={label} className="field-label">
            {label}
            <input
              type="search"
              maxLength={180}
              placeholder={i ? "Any" : "Company, role or notes"}
              className="field"
              name={i ? label.toLowerCase() : "q"}
            />
          </label>
        ))}
        <label className="field-label">
          Status
          <select className="field" name="status">
            <option value="">All stages</option>
            {statuses.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
        <label className="field-label">
          Application date
          <input className="field min-w-0" name="applied_at" type="date" />
        </label>
        <label className="field-label">
          Deadline
          <select className="field" name="deadline">
            <option value="">Any deadline</option>
            <option value="upcoming">Upcoming · 7 days</option>
            <option value="overdue">Overdue</option>
          </select>
        </label>
        <label className="field-label">
          Sort by
          <select name="sort" className="field">
            <option value="priority">Priority</option>
            <option value="recent">Recent activity</option>
            <option value="deadline">Earliest deadline</option>
            <option value="company">Company</option>
            <option value="applied">Recently applied</option>
          </select>
        </label>
        <div className="flex items-end gap-4">
          <button className="primary">
            <Search size={16} />
            Filter
          </button>
          <button
            type="reset"
            className="py-3 text-sm text-brand font-semibold"
          >
            Clear
          </button>
        </div>
      </form>
      {notice}
      {data && (
        <section className="panel space-y-4">
          <h2 className="text-lg font-bold">Applications</h2>
          {!data.items.length ? (
            <p className="text-muted">
              {data.summary.total
                ? "No matching applications. Try clearing your filters."
                : "No applications yet. Add a role to start tracking it."}
            </p>
          ) : (
            <ul className="divide-y divide-line">
              {data.items.map((item) => (
                <li key={item.id}>
                  <a
                    className="grid items-center gap-3 py-4 hover:bg-blue-50 sm:grid-cols-[1fr_1fr_1fr_auto] wrap-anywhere"
                    href={root + "/" + item.id}
                  >
                    <div>
                      <strong>{item.company}</strong>
                      <p className="text-sm text-muted">{item.role}</p>
                    </div>
                    <Status item={item} today={data.summary.today} />
                    <div className="text-sm text-muted">
                      {item.next_action || "No next action"}
                      {item.next_date && " · " + item.next_date}
                      {item.applied_at && (
                        <p className="text-xs">Applied · {item.applied_at}</p>
                      )}
                    </div>
                    <ArrowUpRight
                      aria-hidden
                      className="text-brand max-sm:hidden"
                      size={18}
                    />
                  </a>
                </li>
              ))}
            </ul>
          )}
          <Pages page={page} more={data.more} go={go} />
          <p className="text-xs text-muted">
            Totals cover all applications. Active deadlines exclude offers and
            rejections. Dates use UTC.
          </p>
        </section>
      )}
    </div>
  );
}
