"use client";
import { useState } from "react";
import {
  root,
  type Application,
  type Activity,
  type Review,
  type Page,
} from "@/lib/applications";
import { Editor } from "./editor";
import { Status, useResource, useWrite, Pages } from "./shared";

function Timeline({
  path,
  save,
}: {
  path: string;
  save: (a: Application) => void;
}) {
  const [page, go] = useState(1);
  const { data, notice } = useResource<Page<Activity>>(
    path + "/events?page=" + page,
  );
  const { busy, error, write } = useWrite();
  return (
    <section className="panel space-y-4">
      <h2 className="font-bold text-xl">Activity history</h2>
      <form
        className="flex flex-wrap gap-3 items-end"
        onSubmit={(e) => {
          e.preventDefault();
          void write(
            path + "/events",
            { note: new FormData(e.currentTarget).get("note") },
            save,
          );
        }}
      >
        <label className="field-label flex-1 basis-48">
          Milestone
          <input
            name="note"
            required
            maxLength={1000}
            className="field"
            placeholder="Record an update"
          />
        </label>
        <button disabled={busy} className="primary">
          Add event
        </button>
      </form>
      {error}
      {notice}
      <ol className="border-l border-line ml-1 space-y-5">
        {data?.items.map((e) => (
          <li key={e.id} className="pl-5 relative text-sm">
            <span className="absolute -left-1 top-1.5 h-2 w-2 rounded-full bg-brand" />
            <strong>{e.event_type}</strong>
            <p className="text-xs text-muted mb-1">
              {new Date(e.created_at).toLocaleString()}
            </p>
            {e.details.map((d, i) => (
              <p key={i} className="whitespace-pre-wrap">
                {d}
              </p>
            ))}
          </li>
        ))}
      </ol>
      {data && <Pages page={page} more={data.more} go={go} />}
    </section>
  );
}

function Agent({
  path,
  save,
  item,
}: {
  path: string;
  save: (a: Application) => void;
  item: Application;
}) {
  const [review, setReview] = useState<Review>();
  const { busy, error, write } = useWrite();
  const suggestion = review?.suggestion;
  return (
    <section className="panel space-y-4 text-sm">
      <h2 className="text-xl font-bold">Application Agent</h2>
      {!review ? (
        <>
          <p className="text-muted">
            Review this stage, deadlines and recent activity for a suggested
            next action.
          </p>
          <button
            disabled={busy}
            className="primary"
            onClick={() => write<Review>(path + "/review", {}, setReview)}
          >
            Review application
          </button>
        </>
      ) : (
        <>
          {suggestion ? (
            <>
              <p className="font-semibold text-muted">Recorded facts</p>
              <ul className="space-y-1">
                {suggestion.facts.map((f) => (
                  <li key={f}>{f}</li>
                ))}
              </ul>
              <div className="space-y-2 rounded-xl bg-blue-50 p-4">
                <p className="text-xs text-brand font-bold uppercase">
                  Suggestion · {suggestion.priority} priority
                </p>
                <strong className="block">{suggestion.title}</strong>
                <p>{suggestion.explanation}</p>
                <p>{suggestion.action}</p>
                {suggestion.module && (
                  <a
                    href={"/" + suggestion.module}
                    className="text-brand underline"
                  >
                    Open {suggestion.module}
                  </a>
                )}
              </div>
              {item.next_action !== suggestion.action && (
                <>
                  <p className="text-muted">
                    Accepting replaces the next action and clears its date.
                    Nothing is sent.
                  </p>
                  <button
                    disabled={busy}
                    className="primary"
                    onClick={() =>
                      write(
                        path + "/accept",
                        { run_id: review.run.id, action: suggestion.action },
                        save,
                      )
                    }
                  >
                    Accept suggestion
                  </button>
                </>
              )}
            </>
          ) : (
            <p>No suggested actions for this stage.</p>
          )}
          <p className="text-xs text-muted">
            Review {review.run.status} · {review.run.id}
          </p>
        </>
      )}
      {error}
    </section>
  );
}

export function Detail({ id }: { id: string }) {
  const path = root + "/" + id;
  const { data, notice } = useResource<Application>(path);
  const [saved, setSaved] = useState<Application>();
  const [edit, setEdit] = useState(false);
  const { busy, error, write } = useWrite();
  const item = saved || data;
  if (!item) return notice;
  if (edit)
    return (
      <Editor
        item={item}
        onClose={(value) => {
          if (value) setSaved(value);
          setEdit(false);
        }}
      />
    );
  return (
    <div className="space-y-6 wrap-anywhere">
      <header className="flex flex-wrap gap-4 items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">{item.company}</h1>
          <p className="mt-1 text-lg text-muted">{item.role}</p>
        </div>
        <div className="flex gap-4">
          <button className="primary" onClick={() => setEdit(true)}>
            Edit application
          </button>
          <button
            className="text-sm text-rose-800"
            disabled={busy}
            onClick={() => {
              if (
                confirm(
                  "Delete this application and all its activity? This cannot be undone.",
                )
              )
                void write(
                  path + "?revision=" + item.revision,
                  {},
                  () => window.location.assign(root),
                  "DELETE",
                );
            }}
          >
            Delete
          </button>
        </div>
      </header>
      {error}
      {saved && (
        <p role="status" className="text-sm text-emerald-800">
          Application updated
        </p>
      )}
      <div
        className="grid items-start gap-5 lg:grid-cols-[3fr_2fr]"
        key={item.revision}
      >
        <div className="space-y-5 min-w-0">
          <section className="panel space-y-4 text-sm">
            <Status item={item} />
            <p>Applied · {item.applied_at || "No date recorded"}</p>
            <div>
              <h2 className="font-semibold">Next action</h2>
              <p>
                {item.next_action || "None set"}{" "}
                {item.next_date && " · " + item.next_date}
              </p>
            </div>
            <div>
              <h2 className="font-semibold">Interview rounds</h2>
              {item.rounds.length
                ? item.rounds.map((r, i) => (
                    <p key={i}>
                      {r.name} · {r.scheduled || "Unscheduled"}
                    </p>
                  ))
                : "No rounds yet"}
            </div>
            <div>
              <h2 className="font-semibold">Notes</h2>
              <p className="whitespace-pre-wrap">{item.notes || "No notes"}</p>
            </div>
            <div className="flex flex-wrap gap-3 font-semibold text-brand">
              {item.job_id && <a href={"/jobs/" + item.job_id}>Saved job →</a>}
              {item.version_id && (
                <a href={"/resume-tailor/" + item.version_id}>
                  Tailored resume →
                </a>
              )}
            </div>
          </section>
          <Timeline path={path} save={setSaved} />
        </div>
        <Agent path={path} item={item} save={setSaved} />
      </div>
    </div>
  );
}
