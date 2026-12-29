"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, useRef, useEffect, type FormEvent } from "react";
import { type SessionView, type Run, path, kinds } from "@/lib/interviews";
import { jobRequest } from "@/lib/jobs";
import { errorMessage } from "@/lib/student";
import { link } from "@/lib/learning";

export function Session({ initial }: { initial: SessionView }) {
  const router = useRouter();
  const [run, setRun] = useState(initial.run),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const [body, setBody] = useState(""),
    token = useRef("");
  const { question } = initial;
  const polling = run.status === "creating" || run.status === "evaluating";
  const url = path(run.id);
  useEffect(() => {
    if (!polling) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>,
      remaining = 240;
    async function check() {
      try {
        const next = await jobRequest<Run>(url + "/status", "GET", undefined, controller.signal);
        if (controller.signal.aborted) return;
        if (next.run_id !== run.run_id || next.status !== run.status) {
          window.location.reload();
          return;
        }
        setRun(next);
        if (--remaining > 0) timer = setTimeout(check, next.status === "creating" ? 2000 : 4000);
        else setError("Status checks paused. Reload for the latest update.");
      } catch (e) {
        if (!controller.signal.aborted) setError(errorMessage(e));
      }
    }
    timer = setTimeout(check, 1500);
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [url, polling, run.run_id, run.status]);
  async function send(endpoint: string, payload: object) {
    setBusy(true);
    setError("");
    try {
      await jobRequest(url + "/" + endpoint, "POST", payload);
      router.refresh();
    } catch (e) {
      setError(errorMessage(e));
      setBusy(false);
    }
  }
  function answer(e: FormEvent) {
    e.preventDefault();
    if (!question || !body.trim() || busy) return;
    token.current ||= crypto.randomUUID();
    void send("answers", { request_id: token.current, question_id: question.id, body });
  }
  function transition(action: "retry" | "abandon") {
    if (
      action === "abandon" &&
      !window.confirm("End this interview without feedback? You cannot resume it afterwards.")
    )
      return;
    void send("transition", { run_id: run.run_id, action });
  }
  return (
    <section className="panel space-y-5">
      {question && (
        <form onSubmit={answer} className="space-y-5">
          <div className="flex flex-wrap justify-between gap-2 text-sm font-semibold text-brand">
            <span>
              Question {run.current_index + 1} of {run.count}
            </span>
            <span>
              {kinds[question.category]} · {question.source}
            </span>
          </div>
          <progress
            aria-label="Answers saved"
            value={run.current_index}
            max={run.count}
            className="block h-2 w-full accent-blue-700"
          />
          <h2 id="question" aria-live="polite" className="text-xl leading-relaxed font-semibold">
            {question.text}
          </h2>
          <label className="field-label">
            Your answer
            <textarea
              required
              maxLength={1500}
              rows={7}
              className="field"
              value={body}
              disabled={busy}
              aria-describedby="question limit"
              onChange={(e) => {
                setBody(e.target.value);
                token.current = "";
              }}
            />
          </label>
          <p id="limit" className="text-sm text-muted">
            {body.length}/1500 characters · Only submitted answers are saved. You can return from
            history.
          </p>
          <button className="primary" disabled={busy || !body.trim()}>
            {busy
              ? "Saving…"
              : run.current_index + 1 === run.count
                ? "Submit and evaluate"
                : "Submit answer"}
          </button>
        </form>
      )}
      {polling && (
        <div role="status" className="space-y-3">
          <h2 className="text-xl font-bold">
            {run.status === "creating" ? "Preparing questions" : "Evaluating your answers"}
          </h2>
          {run.status === "evaluating" ? (
            <>
              <progress
                aria-label="Answers evaluated"
                className="w-full accent-blue-700"
                value={run.evaluated}
                max={run.count}
              />
              <p>
                {run.evaluated} of {run.count} evaluated · All answers saved
              </p>
            </>
          ) : (
            <p className="capitalize">{run.stage}…</p>
          )}
          <p className="text-sm text-muted">
            The local model may take several minutes. You can leave and return from history.
          </p>
        </div>
      )}
      {run.status === "failed" && (
        <div className="space-y-3">
          <h2 className="text-xl font-semibold">
            {run.current_index ? "Evaluation paused" : "Couldn’t prepare questions"}
          </h2>
          <p role="alert">
            {run.error_code === "source_changed"
              ? "Check your sources and start a new session if they changed."
              : run.error_code === "provider_failed"
                ? "The local model was unavailable or took too long. Try again in a few minutes."
                : run.error_code === "invalid_output"
                  ? "The coach couldn’t verify the model response. Retry to generate a fresh one."
                  : "The coach couldn’t finish this run. Please try again."}{" "}
            {run.current_index > 0 && "Your answers are saved."}
          </p>
          <button className="primary" disabled={busy} onClick={() => transition("retry")}>
            Retry {run.current_index ? "evaluation" : "planning"}
          </button>
        </div>
      )}
      {run.status === "abandoned" ? (
        <p>
          This interview ended without feedback.{" "}
          <Link prefetch={false} className={link} href="/interviews/new">
            Start another
          </Link>
        </p>
      ) : (
        <button className={link} disabled={busy} onClick={() => transition("abandon")}>
          Abandon interview
        </button>
      )}
      {error && (
        <div role="alert" className="error">
          {error}{" "}
          <button className={link} onClick={() => window.location.reload()}>
            Reload session
          </button>
        </div>
      )}
    </section>
  );
}
