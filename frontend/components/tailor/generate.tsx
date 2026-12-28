"use client";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { jobRequest } from "@/lib/jobs";
import {
  link,
  path,
  report,
  stamp,
  stages,
  target,
  type Run,
  type Source,
  type Layout,
  type Entry,
} from "@/lib/tailor";

function useGenerate() {
  const router = useRouter();
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const last = useRef({ body: "", id: "" });
  async function generate(s: Source, parent_id?: string, edits?: Layout) {
    setBusy(true);
    setError("");
    const { job_id, resume_id, resume_version_id, match_id } = s;
    const body = { job_id, resume_id, resume_version_id, match_id, parent_id, edits };
    const encoded = JSON.stringify(body);
    if (last.current.body !== encoded) last.current = { body: encoded, id: crypto.randomUUID() };
    try {
      const run = await jobRequest<Run>(path, "POST", { ...body, request_id: last.current.id });
      router.push("/resume-tailor/" + run.id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not start. Try again.");
      setBusy(false);
    }
  }
  return { generate, busy, error };
}

export function Start({ sources }: { sources: Source[] }) {
  const [selected, setSelected] = useState("");
  const { generate, busy, error } = useGenerate();
  const source = sources.find((s) => s.match_id === selected);
  return (
    <div className="space-y-4 pb-2">
      {sources.map((s) => (
        <label
          key={s.match_id}
          className="flex cursor-pointer items-start gap-3 rounded-xl border border-line p-4 has-checked:border-brand has-checked:bg-blue-50"
        >
          <input
            type="radio"
            className="mt-1.5"
            name="report"
            checked={selected === s.match_id}
            onChange={() => setSelected(s.match_id)}
            disabled={busy}
          />
          <span>
            <strong>{target(s)}</strong>
            <span className="block text-sm text-muted">
              {s.filename} · Version {s.version_number} · JD revision {s.revision} ·{" "}
              {stamp(s.created_at)}
            </span>
          </span>
        </label>
      ))}
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <div className="flex flex-wrap items-center gap-4">
        <button
          className="primary"
          disabled={!source || busy}
          onClick={() => source && generate(source)}
        >
          {busy ? "Starting…" : "Generate tailored resume"}
        </button>
        {source && (
          <a className={link} href={report(source)}>
            Review match
          </a>
        )}
      </div>
    </div>
  );
}

export function Revise({ run, sections }: { run: Entry; sections: string[] }) {
  const { generate, busy, error } = useGenerate();
  const [first, setFirst] = useState(run.edits.first || ""),
    [omit, setOmit] = useState(run.edits.omit);
  const available = Array.from(new Set([...sections, ...run.edits.omit])).filter(
    (s) => s !== "Contact",
  );
  return (
    <section className="panel space-y-4">
      <h2 className="text-lg font-semibold">Create another version</h2>
      <p className="text-sm text-muted">
        Each change or regeneration creates a new locked version with its own quiz. To change facts,
        correct your original and run Job Matcher again.
      </p>
      <details>
        <summary className={link}>Edit sections</summary>
        <label className="field-label mt-4">
          Lead section
          <select
            className="field"
            value={first}
            onChange={(e) => setFirst(e.target.value)}
            disabled={busy}
          >
            <option value="">Choose by relevance</option>
            {available
              .filter((s) => !omit.includes(s))
              .map((s) => (
                <option key={s}>{s}</option>
              ))}
          </select>
        </label>
        <fieldset className="my-4 space-y-2 text-sm" disabled={busy}>
          <legend className="mb-2 font-semibold">Include sections</legend>
          {available.map((s) => (
            <label className="flex gap-2" key={s}>
              <input
                type="checkbox"
                checked={!omit.includes(s)}
                disabled={
                  first === s || (!omit.includes(s) && available.length - omit.length === 1)
                }
                onChange={(e) =>
                  setOmit(e.target.checked ? omit.filter((v) => v !== s) : [...omit, s])
                }
              />
              {s}
            </label>
          ))}
        </fieldset>
        <button
          className="primary"
          disabled={busy}
          onClick={() => generate(run.source, run.id, { first: first || null, omit })}
        >
          Create edited version
        </button>
      </details>
      <button
        className={link}
        disabled={busy}
        onClick={() => generate(run.source, run.id, run.edits)}
      >
        {busy ? "Starting…" : "Regenerate with saved settings"}
      </button>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
    </section>
  );
}

export function Progress({ initial }: { initial: Run }) {
  const [run, setRun] = useState(initial),
    [error, setError] = useState(false);
  useEffect(() => {
    if (initial.stage === "failed") return;
    const controller = new AbortController();
    let timer: number;
    let remaining = 140;
    async function check() {
      try {
        const next = await jobRequest<Run>(
          path + "/" + initial.id + "/status",
          "GET",
          undefined,
          controller.signal,
        );
        if (controller.signal.aborted) return;
        if (next.stage === "ready") {
          window.location.reload();
          return;
        }
        setRun(next);
        if (next.stage !== "failed") {
          if (--remaining === 0) setError(true);
          else timer = window.setTimeout(check, 1800);
        }
      } catch {
        if (!controller.signal.aborted) setError(true);
      }
    }
    timer = window.setTimeout(check, 1200);
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [initial]);
  const failed = run.stage === "failed";
  return (
    <section className="panel space-y-3">
      <h1 className="text-xl font-bold">AI Resume Tailor</h1>
      <p role="status">{stages[run.stage]}</p>
      {error ? (
        <p role="alert">
          Could not check progress.{" "}
          <button className={link} onClick={() => window.location.reload()}>
            Retry
          </button>
        </p>
      ) : failed ? (
        <p role="alert" className="error">
          {run.error_code === "review_evidence"
            ? "We need more supported details to verify this version and build five questions. Review the original, match or included sections."
            : run.error_code === "provider_failed"
              ? "The local writing model is unavailable. Check the model settings and retry."
              : run.error_code === "source_changed"
                ? "Review your resume and rerun Job Matcher."
                : run.error_code === "export_failed"
                  ? "One of the files could not be verified. Check for unsupported characters and retry."
                  : "This run could not finish. Try again from your saved match."}
        </p>
      ) : (
        <p className="text-muted">You can leave this page and return from your versions.</p>
      )}
    </section>
  );
}
