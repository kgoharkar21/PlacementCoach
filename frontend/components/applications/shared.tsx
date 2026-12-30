"use client";
import { useState, useEffect, useRef } from "react";
import { jobRequest } from "@/lib/jobs";
import { errorMessage } from "@/lib/student";
import type { Item } from "@/lib/applications";

export function useResource<T>(path: string) {
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState<{
    key: string;
    data?: T;
    error?: string;
  }>();
  const key = path + "#" + attempt;
  useEffect(() => {
    const controller = new AbortController();
    jobRequest<T>(path, "GET", undefined, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setResult({ key, data });
      })
      .catch((e) => {
        if (!controller.signal.aborted)
          setResult({ key, error: errorMessage(e) });
      });
    return () => controller.abort();
  }, [key, path]);
  const current = result?.key === key ? result : undefined;
  const notice = current?.error ? (
    <p role="alert" className="error">
      {current.error}{" "}
      <button
        type="button"
        className="underline"
        onClick={() => setAttempt((x) => x + 1)}
      >
        Retry
      </button>
    </p>
  ) : !current ? (
    <p role="status" className="py-4 text-muted">
      Loading…
    </p>
  ) : null;
  return { data: current?.data, notice };
}

// A transport retry of unchanged input keeps its request key.
export function useWrite() {
  const last = useRef({ fingerprint: "", key: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function write<T>(
    path: string,
    data: object,
    success: (value: T) => void,
    method = "POST",
  ) {
    if (busy) return;
    setBusy(true);
    setError("");
    const fingerprint = JSON.stringify([path, method, data]);
    if (last.current.fingerprint !== fingerprint)
      last.current = { fingerprint, key: crypto.randomUUID() };
    try {
      const value = await jobRequest<T>(
        path,
        method,
        method === "DELETE"
          ? undefined
          : { ...data, request_id: last.current.key },
      );
      last.current.fingerprint = "";
      success(value);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }
  return {
    busy,
    write,
    error: error ? (
      <p role="alert" className="error">
        {error}
      </p>
    ) : null,
  };
}

export function Status({
  item,
  today = new Date().toISOString().slice(0, 10),
}: {
  item: Item;
  today?: string;
}) {
  const closed = ["Offer", "Rejected"].includes(item.status);
  const days = item.deadline
    ? (Date.parse(item.deadline) - Date.parse(today)) / 86400000
    : null;
  return (
    <div className="flex flex-wrap gap-2 items-center text-xs font-semibold">
      <span
        className={
          "rounded-full px-3 py-1 " +
          (item.status === "Offer"
            ? "bg-emerald-100 text-emerald-900"
            : closed
              ? "bg-slate-100 text-muted"
              : "bg-blue-50 text-blue-800")
        }
      >
        {item.status}
      </span>
      {days !== null && (
        <span
          className={
            !closed && days < 0
              ? "text-rose-800"
              : !closed && days <= 7
                ? "text-amber-800"
                : "text-muted"
          }
        >
          {closed
            ? "Deadline"
            : days < 0
              ? "Overdue"
              : days === 0
                ? "Due today"
                : days <= 7
                  ? "Upcoming"
                  : "Deadline"}{" "}
          · {item.deadline}
        </span>
      )}
    </div>
  );
}

export function Pages({
  page,
  more,
  go,
}: {
  page: number;
  more: boolean;
  go: (n: number) => void;
}) {
  if (page === 1 && !more) return null;
  return (
    <div className="flex gap-4 items-center text-sm font-semibold text-brand">
      <button
        disabled={page === 1}
        className="disabled:text-muted"
        onClick={() => go(page - 1)}
      >
        Previous
      </button>
      <span className="text-muted">Page {page}</span>
      <button
        disabled={!more}
        className="disabled:text-muted"
        onClick={() => go(page + 1)}
      >
        Next
      </button>
    </div>
  );
}
