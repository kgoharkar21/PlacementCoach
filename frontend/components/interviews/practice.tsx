"use client";
import Link from "next/link";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { jobRequest } from "@/lib/jobs";
import { type Suggestion, type Practice, path } from "@/lib/interviews";
import { errorMessage } from "@/lib/student";
import { link, planPath } from "@/lib/learning";
export function PracticeItem({ item, id }: { item: Suggestion | Practice; id: string }) {
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const router = useRouter();
  async function act(action: "accept" | "dismiss" | "complete" | "reopen") {
    setBusy(true);
    setError("");
    try {
      await jobRequest(path(id) + "/practice/" + item.answer_id, "POST", { action });
      router.refresh();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <article className="space-y-2 py-4">
      <h3 className="font-semibold">{item.topic}</h3>
      <p className="text-sm">{item.instruction}</p>
      <div className="flex flex-wrap items-center gap-4 text-sm">
        {item.status === "pending" && (
          <button className="primary" disabled={busy} onClick={() => act("accept")}>
            Add to Learning
          </button>
        )}
        {item.status === "existing" && (
          <Link
            prefetch={false}
            className={link}
            href={item.plan_id ? planPath(item.plan_id) : "/learning/practice"}
          >
            Already planned · View task
          </Link>
        )}
        {(item.status === "pending" || item.status === "existing") && (
          <button disabled={busy} className={link} onClick={() => act("dismiss")}>
            Dismiss
          </button>
        )}
        {item.status === "dismissed" && <span>Dismissed</span>}
        {item.status === "accepted" && (
          <>
            <span>Added to Learning</span>
            <button disabled={busy} className={link} onClick={() => act("complete")}>
              Mark complete
            </button>
          </>
        )}
        {item.status === "completed" && (
          <>
            <span>Completed</span>
            <button disabled={busy} className={link} onClick={() => act("reopen")}>
              Reopen task
            </button>
          </>
        )}
        <Link prefetch={false} className={link} href={path(id) + "#answer-" + item.answer_id}>
          Review answer
        </Link>
      </div>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
    </article>
  );
}
