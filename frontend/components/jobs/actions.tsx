"use client";
import { useEffect, useState, useRef } from "react";
import { LoaderCircle } from "lucide-react";
import { jobRequest, stages, matchPath, reportPath, type Run } from "@/lib/jobs";
import { errorMessage } from "@/lib/student";

export function JobAction({
  id,
  restore = false,
  run,
  requirement,
}: {
  id: string;
  restore?: boolean;
  run?: Run;
  requirement?: string;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const key = useRef("");
  async function act() {
    if (
      !restore &&
      !window.confirm(
        run
          ? "Confirm you do not currently meet this full requirement? A new report will preserve your response."
          : "Move this job and all reports to private trash?",
      )
    )
      return;
    setBusy(true);
    try {
      if (run) {
        key.current ||= crypto.randomUUID();
        const next = await jobRequest<Run>(matchPath(run) + "/confirm-missing", "POST", {
          request_id: key.current,
          requirement_id: requirement,
          confirm: true,
        });
        window.location.assign(reportPath(next));
      } else {
        await jobRequest("/jobs/" + id + (restore ? "/restore" : ""), restore ? "POST" : "DELETE");
        window.location.replace("/jobs");
      }
    } catch (e) {
      setError(errorMessage(e));
      setBusy(false);
    }
  }
  return (
    <div>
      <button
        type="button"
        disabled={busy}
        onClick={act}
        className="cursor-pointer text-sm font-semibold text-brand hover:underline"
      >
        {busy
          ? "Saving…"
          : run
            ? "I don’t meet this requirement"
            : restore
              ? "Restore job"
              : "Delete job"}
      </button>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}

export function Progress({ run }: { run: Run }) {
  const [stage, setStage] = useState(run.status);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    let timer: number;
    async function poll() {
      try {
        const row = await jobRequest<Run>(
          matchPath(run) + "/status",
          "GET",
          undefined,
          controller.signal,
        );
        if (controller.signal.aborted) return;
        if (row.completed_at) {
          window.location.reload();
          return;
        }
        setStage(row.status);
        timer = window.setTimeout(poll, 1800);
      } catch (e) {
        if (!controller.signal.aborted) setError(errorMessage(e));
      }
    }
    timer = window.setTimeout(poll, 900);
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [run]);
  return (
    <section className="panel space-y-3">
      {error ? (
        <>
          <p className="error" role="alert">
            {error}
          </p>
          <button className="primary" onClick={() => window.location.reload()}>
            Check again
          </button>
        </>
      ) : (
        <>
          <h2 className="flex items-center gap-3 font-semibold" role="status">
            <LoaderCircle className="animate-spin text-brand" />
            {stages[stage]}
          </h2>
          <p className="text-sm text-muted">
            You can leave this page and return through analysis history.
          </p>
        </>
      )}
    </section>
  );
}
