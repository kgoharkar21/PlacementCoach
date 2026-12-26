"use client";
import { useState, useEffect, type FormEvent } from "react";
import { jobRequest } from "@/lib/jobs";
import {
  days,
  link,
  matchLink,
  planPath,
  reportPath,
  sourceLabel,
  stamp,
  type Task,
  type Stats,
  type Plan,
  type Roadmap,
} from "@/lib/learning";

type Save = (suffix: string, body: object, method?: string) => Promise<boolean>;
function Progress({ stats: s }: { stats: Stats }) {
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap justify-between gap-2 text-sm font-semibold">
        <span>
          {s.completed} of {s.total} completed
        </span>
        <span>{s.percent}%</span>
      </div>
      <progress
        className="block h-2 w-full accent-brand"
        aria-label="Task completion"
        value={s.percent}
        max={100}
      />
      <p className="text-sm text-muted">
        {s.in_progress} in progress · {s.total - s.completed - s.in_progress} not started ·{" "}
        {s.overdue} overdue · {s.minutes} min total
      </p>
    </div>
  );
}

function TaskForm({ task, plan, add, save }: { task: Task; plan: Plan; add: boolean; save: Save }) {
  const d = task.details;
  const [open, setOpen] = useState(false);
  const draft = plan.status === "draft";
  const caption = add ? "Add related task" : draft ? "Edit task" : "Reschedule";
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const fields = {
      title: draft ? form.get("title") : d.title,
      description: draft ? form.get("description") : d.description,
      minutes: draft ? Number(form.get("minutes")) : d.minutes,
      due: form.get("due"),
    };
    const ok = add
      ? await save("/tasks", { fields, criteria: form.get("criteria"), related_task_id: task.id })
      : await save("/tasks/" + task.id, { fields }, "PUT");
    if (ok) setOpen(false);
  }
  return open ? (
    <form className="mt-4 w-full space-y-3 rounded-xl bg-slate-50 p-4" onSubmit={submit}>
      <h4 className="font-semibold">
        {caption} · {d.topic.skill}
      </h4>
      {draft && (
        <>
          <label className="field-label">
            Task title
            <input
              className="field"
              required
              maxLength={600}
              name="title"
              defaultValue={add ? "" : d.title}
            />
          </label>
          <label className="field-label">
            Description
            <textarea
              className="field"
              required
              maxLength={1000}
              name="description"
              defaultValue={add ? "" : d.description}
            />
          </label>
          {add && (
            <label className="field-label">
              Completion criteria
              <input className="field" required maxLength={1000} name="criteria" />
            </label>
          )}
          <label className="field-label">
            Estimated minutes
            <input
              type="number"
              className="field"
              required
              name="minutes"
              min={1}
              max={plan.preferences.minutes}
              defaultValue={add ? "" : d.minutes}
            />
          </label>
        </>
      )}
      <label className="field-label">
        Due date
        <input
          type="date"
          className="field min-w-0"
          required
          name="due"
          min={plan.preferences.start}
          max={plan.preferences.target}
          defaultValue={d.due}
        />
      </label>
      <button className="primary">{add ? "Add task" : "Save task"}</button>{" "}
      <button className={link} type="button" onClick={() => setOpen(false)}>
        Cancel
      </button>
    </form>
  ) : (
    <button className={link} onClick={() => setOpen(true)}>
      {caption}
    </button>
  );
}

function Activity({
  task,
  plan,
  save,
  first,
  last,
  today,
}: {
  task: Task;
  plan: Plan;
  save: Save;
  first: boolean;
  last: boolean;
  today: string;
}) {
  const d = task.details;
  const draft = plan.status === "draft",
    done = task.status === "completed";
  const action = (action: string) => save("/tasks/" + task.id, { action }, "PUT");
  return (
    <article className="space-y-3 border-t border-line py-5 text-sm">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-semibold text-muted">
          {d.due} · {d.minutes} min ·{" "}
          <span className="capitalize">{d.topic.priority} priority</span>
        </p>
        <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold capitalize">
          {task.status.replaceAll("_", " ")}
        </span>
      </div>
      {!done && d.due < today && <strong className="text-rose-800">Overdue</strong>}
      <h3 className="text-lg font-bold">{d.title}</h3>
      <p className="text-muted">
        {d.topic.requirement_id} · {d.topic.skill} ·{" "}
        {d.topic.confirmed ? "Confirmed gap" : "Partial match"} ·{" "}
        {
          {
            generated: "AI generated",
            edited: "AI generated, edited by you",
            student: "Added by you",
          }[d.origin]
        }
      </p>
      {d.topic.prerequisites.length > 0 && <p>After {d.topic.prerequisites.join(", ")}</p>}
      <p>
        <strong>Objective</strong> · {d.objective}
      </p>
      <p className="whitespace-pre-wrap">{d.description}</p>
      {d.activity !== d.description && <p>{d.activity}</p>}
      <p className="rounded-xl bg-blue-50 p-3">
        <strong>Done when</strong> · {d.criteria}
      </p>
      {d.resource ? (
        <details>
          <summary className={link}>Cited study note · {d.resource.title}</summary>
          <blockquote className="my-2">{d.resource.excerpt}</blockquote>
          <p className="text-xs text-muted">
            Document {d.resource.document_id} · Chunk {d.resource.chunk_id}
          </p>
        </details>
      ) : (
        <p className="text-muted">
          Resource not yet verified · Look for a {d.resource_type} on {d.topic.skill}.
        </p>
      )}
      {task.completed_at && (
        <p className="font-semibold text-emerald-800">Completed {stamp(task.completed_at)}</p>
      )}
      {plan.status !== "archived" && (
        <div className="flex flex-wrap items-center gap-x-5 gap-y-3 pt-2">
          {draft ? (
            <>
              {!first && (
                <button className={link} onClick={() => action("up")}>
                  Move up
                </button>
              )}
              {!last && (
                <button className={link} onClick={() => action("down")}>
                  Move down
                </button>
              )}
              <button
                className="cursor-pointer font-semibold text-rose-800"
                onClick={() => {
                  if (window.confirm("Dismiss this task from the draft?")) void action("dismiss");
                }}
              >
                Dismiss
              </button>
              <TaskForm plan={plan} task={task} save={save} add />
            </>
          ) : (
            <>
              {task.status === "not_started" && (
                <button className={link} onClick={() => action("start")}>
                  Start task
                </button>
              )}
              {!done && (
                <button className="primary" onClick={() => action("complete")}>
                  Mark complete
                </button>
              )}
              {task.status !== "not_started" && (
                <button className={link} onClick={() => action("reopen")}>
                  Reopen
                </button>
              )}
            </>
          )}
          {!done && <TaskForm task={task} plan={plan} save={save} add={false} />}
        </div>
      )}
    </article>
  );
}

export function PlanReview({ initial }: { initial: Roadmap }) {
  const [data, setData] = useState(initial);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const { plan, source, progress, weeks, dismissed } = data;
  const path = planPath(plan.id);
  const waiting = plan.stage !== "ready" && plan.stage !== "failed";
  const [stage, setStage] = useState(plan.stage);
  useEffect(() => {
    if (!waiting) return;
    const controller = new AbortController();
    let timer: number,
      attempt = 0;
    async function poll() {
      try {
        const update = await jobRequest<Plan>(
          path + "/status",
          "GET",
          undefined,
          controller.signal,
        );
        if (update.stage === "ready" || update.stage === "failed") {
          window.location.reload();
          return;
        }
        setStage(update.stage);
        if (++attempt < 155) timer = window.setTimeout(poll, 2000);
        else setError("Reload to check the latest status.");
      } catch {
        if (!controller.signal.aborted) setError("Status unavailable. Reload to try again.");
      }
    }
    timer = window.setTimeout(poll, 900);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [path, waiting]);
  const save: Save = async (suffix, body, method = "POST") => {
    if (busy) return false;
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const updated = await jobRequest<Roadmap>(path + suffix, method, {
        ...body,
        revision: plan.revision,
      });
      setData(updated);
      setMessage(suffix === "/approve" ? "Plan approved and saved." : "Changes saved.");
      return true;
    } catch (e) {
      setError(e instanceof Error ? e.message : "Please reload and retry.");
      return false;
    } finally {
      setBusy(false);
    }
  };
  const p = plan.preferences;
  const tasks = weeks.flatMap((w) => w.tasks);
  const next = tasks.find((t) => t.status !== "completed" && t.details.due >= data.today);
  const draft = plan.status === "draft";
  function approve() {
    if (
      plan.parent_id &&
      !window.confirm(
        "Activate this draft and archive previous plans for this report? Their progress will stay in Saved plans.",
      )
    )
      return;
    void save("/approve", { replace: !!plan.parent_id });
  }
  return (
    <div className="space-y-6 wrap-anywhere">
      <div className="flex flex-wrap justify-between gap-3">
        <a href="/learning?tab=plans" className={link}>
          ← Saved plans
        </a>
        <a href={matchLink(source)} className={link}>
          Source job match
        </a>
      </div>
      <header className="space-y-2">
        <p className="font-semibold text-brand capitalize">
          Learning roadmap · {plan.stage === "ready" ? plan.status : stage}
        </p>
        <h1 className="text-3xl font-bold">{data.title}</h1>
        <p className="text-sm text-muted">
          {sourceLabel(source)} · {source.filename} · Version {source.version_number}
        </p>
        <p className="text-sm">
          {p.start} to {p.target} UTC · {p.minutes} min per study day ·{" "}
          {p.days.map((i) => days[i]).join(", ")}
        </p>
        <a className={link} href={reportPath(source.id)}>
          {waiting
            ? "Review skill gaps"
            : "Review gaps and " + (plan.stage === "failed" ? "retry" : "regenerate")}
        </a>
      </header>
      {(error || busy || message) && (
        <p
          className={
            "sticky top-2 z-10 shadow-sm " + (error ? "error" : "rounded-xl bg-blue-50 p-3 text-sm")
          }
          role={error ? "alert" : "status"}
        >
          {error || (busy ? "Saving…" : message)}
        </p>
      )}
      {waiting ? (
        <p role="status" className="panel">
          Preparing your draft · {stage}… You can return from Saved plans.
        </p>
      ) : plan.stage === "failed" ? (
        <p className="error" role="alert">
          Generation stopped ({plan.error_code}). Review your answers, availability and local model
          configuration before retrying.
        </p>
      ) : (
        <fieldset disabled={busy} className="min-w-0 space-y-6">
          <section className="panel space-y-4">
            {draft ? (
              <>
                <h2 className="text-xl font-bold">Review your draft</h2>
                <p>
                  {progress.total} tasks · {progress.minutes} minutes
                </p>
                <p className="text-sm text-muted">
                  Edits save here. Moving tasks swaps their scheduled slots. Keep prerequisites
                  first. Approval starts tracking progress.
                </p>
                {tasks.length ? (
                  <button className="primary" onClick={approve}>
                    Accept and save plan
                  </button>
                ) : (
                  <p>All tasks dismissed. Regenerate or add a related task below.</p>
                )}
              </>
            ) : (
              <>
                <h2 className="text-xl font-bold">Overall progress</h2>
                <Progress stats={progress} />
                {next && plan.status === "active" && (
                  <p className="text-sm">
                    <strong>Up next</strong> · {next.details.due} · {next.details.title}
                  </p>
                )}
                {plan.status === "completed" && <p>All scheduled tasks are complete.</p>}
                {plan.status === "archived" && (
                  <p>Archived plans keep their saved progress and are read-only.</p>
                )}
              </>
            )}
          </section>
          {weeks.map((w) => (
            <section className="panel space-y-4" key={w.number}>
              <p className="font-semibold text-brand">Week {w.number}</p>
              <h2 className="text-xl font-bold">{w.objective}</h2>
              <p className="text-sm text-muted">{w.outcome}</p>
              {draft ? (
                <p className="text-sm">{w.progress.minutes} min planned</p>
              ) : (
                <Progress stats={w.progress} />
              )}
              {w.tasks.map((task) => (
                <Activity
                  key={task.id}
                  task={task}
                  plan={plan}
                  save={save}
                  today={data.today}
                  first={tasks[0] === task}
                  last={tasks.at(-1) === task}
                />
              ))}
            </section>
          ))}
          {dismissed.length > 0 && (
            <details className="panel">
              <summary className={link}>Dismissed tasks ({dismissed.length})</summary>
              {dismissed.map((t) => (
                <div key={t.id} className="mt-3 space-y-2">
                  <p>{t.details.title}</p>
                  {draft && <TaskForm task={t} plan={plan} save={save} add />}
                </div>
              ))}
            </details>
          )}
        </fieldset>
      )}
    </div>
  );
}
