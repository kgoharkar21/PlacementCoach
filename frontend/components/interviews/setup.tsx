"use client";
import Link from "next/link";
import { useRef, useState, type FormEvent } from "react";
import { type Source, sourceLabel, stamp, link } from "@/lib/learning";
import { jobRequest } from "@/lib/jobs";
import { errorMessage } from "@/lib/student";
import { type Run, kinds, path } from "@/lib/interviews";

export function Setup({
  roles,
  skills,
  updated,
  reports,
  more,
  page,
}: {
  roles: string[];
  skills: string[];
  updated: string;
  reports: Source[];
  more: boolean;
  page: number;
}) {
  const [match, setMatch] = useState(""),
    [role, setRole] = useState(""),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const token = useRef("");
  async function start(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    const focus = String(data.get("focus"))
      .split(",")
      .map((t) => t.trim())
      .filter(Boolean);
    if (
      !role.trim() ||
      focus.length > 5 ||
      focus.some((t) => t.length > 80) ||
      new Set(focus.map((t) => t.toLowerCase())).size !== focus.length
    ) {
      setError("Enter a target role and up to five distinct topics of 80 characters each.");
      return;
    }
    setBusy(true);
    setError("");
    token.current ||= crypto.randomUUID();
    try {
      const run = await jobRequest<Run>("/interviews", "POST", {
        role,
        kind: data.get("kind"),
        difficulty: data.get("difficulty"),
        count: Number(data.get("count")),
        focus,
        match_id: match || null,
        profile_at: !match && data.has("confirm") ? updated : null,
        request_id: token.current,
      });
      window.location.assign(path(run.id));
    } catch (err) {
      setError(errorMessage(err));
      setBusy(false);
    }
  }
  return (
    <form
      className="panel space-y-5"
      onSubmit={start}
      onChange={() => {
        token.current = "";
      }}
    >
      <fieldset className="space-y-5" disabled={busy}>
        <label className="field-label">
          Interview source
          <select
            className="field"
            value={match}
            onChange={(e) => {
              const id = e.target.value;
              setMatch(id);
              setRole((reports.find((r) => r.id === id)?.role || "").slice(0, 120));
            }}
          >
            <option value="">Profile and target role</option>
            {reports.map((r) => (
              <option value={r.id} key={r.id}>
                {sourceLabel(r)} · {r.filename} v{r.version_number} · {stamp(r.created_at)} ·{" "}
                {r.id.slice(0, 8)}
              </option>
            ))}
          </select>
        </label>
        <div className="flex flex-wrap gap-3 text-sm text-muted">
          {reports.length
            ? "A saved match uses its exact job description and reviewed resume version."
            : "No completed matches on this page."}
          {page > 1 && (
            <Link prefetch={false} className={link} href={"?page=" + (page - 1)}>
              Newer matches
            </Link>
          )}
          {more && (
            <Link prefetch={false} className={link} href={"?page=" + (page + 1)}>
              Older matches
            </Link>
          )}
          <Link prefetch={false} className={link} href="/jobs">
            Job Matcher
          </Link>
        </div>
        {!match &&
          (skills.length ? (
            <label className="flex items-start gap-2 rounded-xl bg-blue-50 p-4 text-sm">
              <input name="confirm" className="mt-1" type="checkbox" />I confirm these profile
              skills for this session · {skills.join(", ")}
            </label>
          ) : (
            <p className="text-sm text-muted">
              No profile skills saved. Questions can use your role and focus topics alone.
            </p>
          ))}
        <label className="field-label">
          Target role
          <input
            list="roles"
            className="field"
            value={role}
            onChange={(e) => setRole(e.target.value)}
            placeholder="Choose or type a role"
            required
            maxLength={120}
          />
        </label>
        <datalist id="roles">
          {Array.from(
            new Set([
              ...roles,
              "Software Development Engineer",
              "Frontend Developer",
              "Backend Developer",
              "Data Analyst",
              "Business Analyst",
              "General technical role",
            ]),
          ).map((r) => (
            <option key={r} value={r} />
          ))}
        </datalist>
        <div className="grid gap-4 sm:grid-cols-3">
          <label className="field-label">
            Interview type
            <select className="field" name="kind">
              {Object.entries(kinds).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </label>
          <label className="field-label">
            Difficulty
            <select className="field" name="difficulty">
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </select>
          </label>
          <label className="field-label">
            Questions (5–10)
            <input
              className="field"
              name="count"
              type="number"
              min={5}
              max={10}
              defaultValue={5}
              required
            />
          </label>
        </div>
        <label className="field-label">
          Focus topics (optional)
          <input
            className="field"
            name="focus"
            maxLength={410}
            placeholder="SQL, communication, system design"
            aria-describedby="topics"
          />
        </label>
        <p id="topics" className="text-sm text-muted">
          Separate up to five topics with commas. Each submitted answer is saved and final. Leave
          out sensitive details.
        </p>
        <details className="rounded-xl bg-slate-50 p-4 text-sm">
          <summary className={link}>How will my answers be reviewed?</summary>
          <p className="mt-3">
            Technical questions cover correctness, completeness, clarity, relevance and reasoning.
            HR questions cover specificity, structure, reflection, relevance and communication.
            Project questions cover your understanding, contribution, decisions, problem solving and
            trade-offs. Mixed interviews use all three rubrics.
          </p>
          <p className="mt-2">
            Each criterion earns 0–2 points. A skipped or unassessable response earns zero.
            You’ll receive AI practice feedback after your last answer.
          </p>
        </details>
      </fieldset>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <button className="primary" disabled={busy}>
        {busy ? "Starting…" : "Start interview"}
      </button>
    </form>
  );
}
