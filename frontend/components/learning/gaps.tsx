"use client";
import { useRef, useState, type FormEvent } from "react";
import { labels, jobRequest } from "@/lib/jobs";
import {
  days,
  link,
  matchLink,
  planPath,
  reportPath,
  sourceLabel,
  stamp,
  type Topic,
  type Gaps,
  type Plan,
  type Preferences,
} from "@/lib/learning";

const answers = {
  have: "Yes, I have this skill",
  learn: "No, I need to learn it",
  unsure: "I’m not sure yet",
};
const colors = {
  matched: "text-emerald-800 bg-emerald-50",
  partial: "text-amber-900 bg-amber-50",
  unverified: "text-slate-700 bg-slate-100",
  missing: "text-rose-900 bg-rose-50",
};
function Priorities({ topics }: { topics: Topic[] }) {
  return (
    <ol className="divide-y divide-line text-sm">
      {topics.map((t) => (
        <li key={t.skill} className="flex flex-wrap justify-between gap-2 py-3">
          <div>
            <strong>{t.skill}</strong> · {t.requirement_id} · {t.importance}
            <p className="text-muted">
              {t.confirmed ? "Confirmed gap" : "Partial match · practice suggestion"}
              {t.prerequisites.length > 0 && " · After " + t.prerequisites.join(", ")}
            </p>
          </div>
          <span className="font-semibold capitalize text-brand">
            {t.priority} · {t.score} pts
          </span>
        </li>
      ))}
    </ol>
  );
}
export function GapReview({ initial }: { initial: Gaps }) {
  const [data, setData] = useState(initial);
  const [preview, setPreview] = useState<{ preferences: Preferences; topics: Topic[] } | null>(
    null,
  );
  const [busy, setBusy] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const key = useRef("");
  const { source, latest_plan_id: parent } = data;
  const path = reportPath(source.id);
  async function run(label: string, fn: () => Promise<void>) {
    if (busy) return;
    setBusy(label);
    setMessage("");
    setError("");
    try {
      await fn();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Check your connection and try again.");
    } finally {
      setBusy("");
    }
  }
  function reset() {
    setPreview(null);
    key.current = "";
  }
  function confirm(requirement_id: string, answer: string) {
    void run("Saving answer…", async () => {
      const updated = await jobRequest<Gaps>(path + "/confirm", "POST", { requirement_id, answer });
      setData(updated);
      reset();
      setMessage("Answer saved. Your original match is unchanged.");
    });
  }
  function notes(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    void run("Indexing your notes…", async () => {
      const materials = await jobRequest<string[]>("/learning/materials", "POST", {
        title: values.get("title"),
        content: values.get("content"),
        approved: values.has("approved"),
      });
      setData({ ...data, materials });
      form.reset();
      setMessage("Study notes indexed.");
    });
  }
  function review(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const f = new FormData(event.currentTarget);
    void run("Checking your schedule…", async () => {
      const preferences = {
        goal: String(f.get("goal")),
        minutes: Math.round(Number(f.get("hours")) * 60),
        start: String(f.get("start")),
        target: String(f.get("target")),
        days: f.getAll("day").map(Number),
      };
      if (!preferences.days.length) throw Error("Select at least one study day.");
      const topics = await jobRequest<Topic[]>(path + "/priorities", "POST", preferences);
      setPreview({ preferences, topics });
      key.current = crypto.randomUUID();
      setMessage("Schedule checked. Review the priorities before generating.");
    });
  }
  function generate() {
    if (
      !preview ||
      (parent &&
        !window.confirm(
          "Generate another draft? Your existing plans and progress stay saved. Approval will be a separate step.",
        ))
    )
      return;
    void run("Starting the learning planner…", async () => {
      const plan = await jobRequest<Plan>("/learning/plans", "POST", {
        request_id: key.current,
        job_match_id: source.id,
        preferences: preview.preferences,
        clarification_id: data.clarification_id,
        parent_id: parent,
        confirm_regeneration: !!parent,
      });
      window.location.assign(planPath(plan.id));
    });
  }
  return (
    <div className="space-y-6 wrap-anywhere">
      <div className="flex flex-wrap justify-between gap-3">
        <a className={link} href="/learning">
          ← Match reports
        </a>
        <a className={link} href={matchLink(source)}>
          Original job match
        </a>
      </div>
      <header className="space-y-2">
        <p className="text-sm font-semibold text-brand">Skill gap analyzer</p>
        <h1 className="text-3xl font-bold">{sourceLabel(source)}</h1>
        <p className="text-sm text-muted">
          {source.filename} · Version {source.version_number} · {stamp(source.created_at)}
        </p>
      </header>
      <div className="flex flex-wrap items-center gap-4">
        <a className="primary" href="#plan">
          Plan your study time
        </a>
        {parent && (
          <a className={link} href={planPath(parent)}>
            Open latest plan
          </a>
        )}
      </div>
      {(busy || error || message) && (
        <p
          role={error ? "alert" : "status"}
          className={
            "sticky top-2 z-10 shadow-sm " +
            (error ? "error" : "rounded-xl bg-blue-50 p-3 text-sm text-ink")
          }
        >
          {busy || error || message}
        </p>
      )}
      <fieldset disabled={!!busy} className="min-w-0 space-y-5">
        <section className="panel">
          <h2 className="text-xl font-bold">Requirements and evidence</h2>
          <p className="mt-2 mb-4 text-sm text-muted">
            Labels come from the saved match. Answer as many questions as you like. Only an explicit
            need to learn adds an unverified item to your plan.
          </p>
          {data.findings.map((f) => {
            const r = f.requirement,
              a = data.answers[r.id];
            return (
              <article key={r.id} className="space-y-3 border-t border-line py-5 text-sm">
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="text-base font-bold">
                    {r.id} · {r.text}
                  </h3>
                  <span
                    className={"rounded-full px-3 py-1 font-semibold " + colors[f.classification]}
                  >
                    {labels[f.classification]}
                  </span>
                  <span className="text-muted capitalize">
                    {r.importance} · {r.category}
                  </span>
                </div>
                <p>{f.explanation}</p>
                <details>
                  <summary className={link}>Inspect evidence ({f.evidence.length})</summary>
                  <p className="my-2">Job description · {r.source}</p>
                  {f.evidence.map((e) => (
                    <blockquote className="my-2 border-l-2 border-blue-200 pl-3" key={e.key}>
                      {e.text}
                      <p className="text-xs text-muted">
                        {e.origin} · {e.key}
                        {e.citation?.page_number && " · Page " + e.citation.page_number}
                      </p>
                    </blockquote>
                  ))}
                </details>
                {f.classification === "unverified" && (
                  <fieldset>
                    <legend className="font-semibold">Do you have experience with {r.text}?</legend>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {Object.entries(answers).map(([value, label]) => (
                        <button
                          type="button"
                          className="cursor-pointer rounded-xl border border-line px-3 py-2 hover:bg-blue-50 aria-pressed:border-brand aria-pressed:bg-blue-50 aria-pressed:text-brand"
                          key={value}
                          aria-pressed={a?.answer === value}
                          onClick={() => confirm(r.id, value)}
                        >
                          {label}
                        </button>
                      ))}
                    </div>
                    {a && (
                      <p className="mt-2 text-muted">
                        {a.answer === "learn"
                          ? "Confirmed missing"
                          : a.answer === "have"
                            ? "Self-reported · no practice assigned"
                            : "Still unverified"}{" "}
                        · {a.source} · {stamp(a.created_at)}
                      </p>
                    )}
                  </fieldset>
                )}
                {["education", "experience", "certification"].includes(r.category) && (
                  <p className="text-muted">
                    Practice tasks cannot establish credentials, education or experience.
                  </p>
                )}
              </article>
            );
          })}
        </section>
        <section className="panel space-y-4" id="plan">
          <h2 className="text-xl font-bold">Plan your study time</h2>
          {data.topics.length === 0 ? (
            <p>
              No gaps are ready for practice. Check your answers above or choose another report.
            </p>
          ) : (
            <>
              <p className="text-sm text-muted">
                Choose up to 180 days, with 15 minutes to 8 hours per selected day. Dates use UTC.
                These are practice estimates and cannot predict job readiness.
              </p>
              <form className="space-y-4" onChange={reset} onSubmit={review}>
                <div className="grid gap-4 sm:grid-cols-2">
                  <label className="field-label">
                    Target role or learning goal
                    <input
                      name="goal"
                      className="field"
                      required
                      maxLength={180}
                      defaultValue={data.goal}
                    />
                  </label>
                  <label className="field-label">
                    Hours per study day
                    <input
                      name="hours"
                      type="number"
                      className="field"
                      required
                      min={0.25}
                      max={8}
                      step={0.25}
                      placeholder="e.g. 1.5"
                    />
                  </label>
                  <label className="field-label">
                    Start date
                    <input
                      name="start"
                      type="date"
                      required
                      className="field min-w-0"
                      min={data.today}
                      defaultValue={data.today}
                    />
                  </label>
                  <label className="field-label">
                    Target date
                    <input
                      name="target"
                      type="date"
                      required
                      className="field min-w-0"
                      min={data.today}
                    />
                  </label>
                </div>
                <fieldset>
                  <legend className="field-label">Study days</legend>
                  <div className="mt-2 flex flex-wrap gap-3">
                    {days.map((d, i) => (
                      <label key={d} className="rounded-lg bg-slate-50 p-2 text-sm">
                        <input className="accent-brand" name="day" type="checkbox" value={i} /> {d}
                      </label>
                    ))}
                  </div>
                </fieldset>
                <button className="primary">Check schedule and priorities</button>
              </form>
              <h3 className="font-bold">
                {preview ? "Selected priorities" : "Suggested priorities before scheduling"}
              </h3>
              <Priorities topics={preview?.topics || data.topics} />
              <details className="text-sm">
                <summary className={link}>How priorities work</summary>
                <p>
                  Required skills start at 6 points, unspecified at 3 and preferred at 0. Add 2 for
                  a confirmed gap or 1 for a partial match, 1 for a goal match and 2 for a
                  prerequisite. Required topics get 1 more if there’s less than an hour per topic.
                  High starts at 7 and medium at 4. Prerequisites come first.
                </p>
              </details>
              <details>
                <summary className={link}>
                  Optional private study notes ({data.materials.length})
                </summary>
                <p className="my-3 text-sm">
                  Recent notes · {data.materials.join(", ") || "None indexed"}. Only approved study
                  text is searched. Source citations confirm where a passage came from. Check its
                  accuracy yourself.
                </p>
                <form onSubmit={notes} className="space-y-3">
                  <label className="field-label">
                    Note title
                    <input className="field" required name="title" maxLength={180} />
                  </label>
                  <label className="field-label">
                    Study material
                    <textarea
                      className="field"
                      required
                      minLength={40}
                      maxLength={6000}
                      name="content"
                    />
                  </label>
                  <label className="block text-sm">
                    <input type="checkbox" name="approved" required /> I approve storing and
                    indexing these study notes for my plans.
                  </label>
                  <button className={link}>Index notes</button>
                </form>
              </details>
              {preview && (
                <button className="primary" onClick={generate}>
                  {parent ? "Regenerate as new draft" : "Generate draft"}
                </button>
              )}
            </>
          )}
        </section>
      </fieldset>
    </div>
  );
}
