"use client";
import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { jobRequest, reportPath, type Job, type Run } from "@/lib/jobs";
import { errorMessage } from "@/lib/student";
import type { Library, Version } from "@/lib/resumes";

type Profile = {
  updated_at: string;
  technical_skills: string[];
  degree: string | null;
  branch: string | null;
};
type Props = { initial?: Job; library: Library; profile: Profile };
const fields = [
  ["role", "Job title"],
  ["company", "Company"],
  ["location", "Location"],
  ["source_url", "Source URL"],
] as const;

export function Editor({ initial, library, profile }: Props) {
  const [saved, setSaved] = useState(initial);
  const [text, setText] = useState(initial?.description_text || "");
  const [resumes, setResumes] = useState(library);
  const [rid, setRid] = useState("");
  const [versions, setVersions] = useState<Version[]>([]);
  const [vid, setVid] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [dirty, setDirty] = useState(false);
  const createKey = useRef("");
  const runKey = useRef("");
  const facts = [profile.degree, profile.degree && profile.branch, ...profile.technical_skills]
    .filter(Boolean)
    .join(", ");
  const [ready, setReady] = useState(false);
  useEffect(() => {
    const frame = requestAnimationFrame(() => setReady(true));
    return () => cancelAnimationFrame(frame);
  }, []);
  function start(message: string) {
    setBusy(message);
    setError("");
    setNotice("");
  }
  function failed(e: unknown) {
    setError(errorMessage(e));
    setBusy("");
  }
  async function choose(id: string) {
    setRid(id);
    setVid("");
    setVersions([]);
    runKey.current = "";
    if (!id) return;
    start("Loading versions…");
    try {
      const rows = await jobRequest<Version[]>("/resumes/" + id + "/versions");
      setVersions(rows.filter((v) => !v.deleted_at));
      setBusy("");
    } catch (e) {
      setRid("");
      failed(e);
    }
  }
  async function more() {
    start("Loading resumes…");
    try {
      const next = await jobRequest<Library>("/resumes?page=" + (resumes.page + 1));
      setResumes({ ...next, items: [...resumes.items, ...next.items] });
      setBusy("");
    } catch (e) {
      failed(e);
    }
  }
  async function load(file: File) {
    if (file.type !== "application/pdf" || !file.name.toLowerCase().endsWith(".pdf")) {
      setError("Choose a PDF file.");
      return;
    }
    if (text && !window.confirm("Replace the text in this form with the PDF text?")) return;
    start("Reading private PDF…");
    try {
      const data = new FormData();
      data.append("file", file);
      const result = await jobRequest<{ description_text: string }>("/jobs/pdf", "POST", data);
      setText(result.description_text);
      setDirty(true);
      setBusy("");
      setNotice("Review and edit the imported text before saving. The PDF has been discarded.");
    } catch (e) {
      failed(e);
    }
  }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const analyze =
      (event.nativeEvent as SubmitEvent).submitter?.getAttribute("value") === "analyze";
    if (!text.trim()) {
      setError("Enter a job description.");
      return;
    }
    if (analyze && (!rid || !vid)) {
      setError("Select a resume and a confirmed version.");
      return;
    }
    const values = Object.fromEntries(
      fields.map(([key]) => [key, String(form.get(key) || "").trim() || null]),
    );
    if (values.source_url) {
      try {
        const url = new URL(values.source_url);
        if (!/^https?:\/\/[^\s\\]+$/.test(values.source_url) || url.username || url.password)
          throw Error();
      } catch {
        setError("Use a full HTTP or HTTPS address without credentials.");
        return;
      }
    }
    start("Saving job…");
    try {
      let job = saved;
      if (!job || dirty) {
        createKey.current ||= crypto.randomUUID();
        const payload = { ...values, description_text: text };
        job = job
          ? await jobRequest<Job>("/jobs/" + job.id, "PUT", { ...payload, revision: job.revision })
          : await jobRequest<Job>("/jobs", "POST", { ...payload, request_id: createKey.current });
        setSaved(job);
        setDirty(false);
        runKey.current = "";
        setNotice("Job saved. You can return to it from Saved jobs.");
      }
      if (!analyze) {
        window.location.replace("/jobs/" + job.id);
        return;
      }
      setBusy("Starting analysis…");
      runKey.current ||= crypto.randomUUID();
      const run = await jobRequest<Run>("/jobs/" + job.id + "/analyze", "POST", {
        revision: job.revision,
        resume_id: rid,
        resume_version_id: vid,
        confirmed_profile_at: form.has("include") ? profile.updated_at : null,
        request_id: runKey.current,
      });
      window.location.assign(reportPath(run));
    } catch (e) {
      failed(e);
    }
  }
  return (
    <form onSubmit={submit} className="space-y-5">
      <fieldset
        disabled={!ready || !!busy}
        className="panel min-w-0 space-y-4"
        onChange={() => {
          setDirty(true);
          createKey.current = "";
        }}
      >
        <div className="grid gap-4 sm:grid-cols-2">
          {fields.map(([key, label]) => (
            <label key={key} className="field-label">
              {label} <span className="font-normal text-muted">(optional)</span>
              <input
                className="field"
                type={key === "source_url" ? "url" : "text"}
                name={key}
                maxLength={key === "source_url" ? 2048 : 180}
                defaultValue={initial?.[key] || ""}
              />
            </label>
          ))}
        </div>
        <p className="text-xs text-muted">
          The source URL is saved for reference only. We never open it.
        </p>
        <label className="field-label">
          Import JD PDF (optional)
          <input
            type="file"
            accept="application/pdf,.pdf"
            className="field file:mr-3 file:font-semibold file:text-brand"
            onChange={(e) => {
              const file = e.target.files?.[0];
              e.target.value = "";
              if (file) void load(file);
            }}
          />
        </label>
        <label className="field-label">
          Job description
          <textarea
            className="field"
            value={text}
            onChange={(e) => setText(e.target.value)}
            required
            maxLength={12000}
            rows={9}
            placeholder={
              "Required skills: Python, SQL\nPreferred skills: Docker\nResponsibilities: Build dashboards"
            }
          />
        </label>
        <p className="text-xs text-muted">
          {text.length.toLocaleString("en-US")} / 12,000 characters · Use headings and one
          requirement per line for clearer results. Edits create a revision and keep prior reports.
        </p>
      </fieldset>
      <fieldset
        disabled={!ready || !!busy}
        className="panel min-w-0 space-y-4"
        onChange={() => {
          runKey.current = "";
        }}
      >
        <h2 className="text-lg font-semibold">Evidence for analysis</h2>
        <p className="text-sm text-muted">
          Choose a confirmed, indexed version or save this job for later.{" "}
          <Link prefetch={false} className="text-brand" href="/resumes">
            Review resumes
          </Link>
        </p>
        {resumes.total ? (
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="field-label min-w-0">
              Source resume
              <select className="field" value={rid} onChange={(e) => void choose(e.target.value)}>
                <option value="">Choose resume</option>
                {resumes.items.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.latest.filename} · {r.id.slice(0, 8)}
                  </option>
                ))}
              </select>
            </label>
            <label className="field-label min-w-0">
              Exact version
              <select
                className="field"
                disabled={!versions.length}
                value={vid}
                onChange={(e) => setVid(e.target.value)}
              >
                <option value="">Choose version</option>
                {versions.map((v) => (
                  <option key={v.id} value={v.id} disabled={v.status !== "ready"}>
                    Version {v.number} · {v.filename}
                    {v.status !== "ready" ? " · Review first" : ""}
                  </option>
                ))}
              </select>
            </label>
            {resumes.items.length < resumes.total && (
              <button type="button" className="text-brand" onClick={more}>
                Load more resumes
              </button>
            )}
          </div>
        ) : (
          <p className="text-sm">No resumes yet. Upload and confirm a resume to start matching.</p>
        )}
        {facts && (
          <label className="block text-sm">
            <input type="checkbox" name="include" /> I confirm these profile facts and want to
            include them in this run
            <span className="mt-1 block wrap-anywhere text-muted">{facts}</span>
          </label>
        )}
      </fieldset>
      {notice && <p role="status">{notice}</p>}
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <div className="flex flex-wrap items-center gap-5">
        <button className="primary" type="submit" value="save" disabled={!ready || !!busy}>
          {saved ? "Save changes" : "Save job"}
        </button>
        <button className="primary" type="submit" value="analyze" disabled={!ready || !!busy}>
          {saved && !dirty ? "Analyze job" : "Save and analyze"}
        </button>
        {busy && <span role="status">{busy}</span>}
      </div>
    </form>
  );
}
