"use client";
import { useState } from "react";
import { Trash2, Undo2 } from "lucide-react";
import { change } from "@/lib/resumes";
import { errorMessage } from "@/lib/student";
export function Trash({ path, restore = false }: { path: string; restore?: boolean }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const subject = path.includes("/versions/") ? "version" : "resume";
  async function update() {
    if (
      !restore &&
      !window.confirm("Move this " + subject + " to private trash? You can restore it later.")
    )
      return;
    setBusy(true);
    try {
      await change(path + (restore ? "/restore" : ""), restore ? "POST" : "DELETE");
      window.location.reload();
    } catch (e) {
      setError(errorMessage(e));
      setBusy(false);
    }
  }
  return (
    <div>
      <button
        disabled={busy}
        onClick={update}
        className={
          "flex cursor-pointer items-center gap-1.5 py-2 text-sm font-semibold " +
          (restore ? "text-brand" : "text-rose-700")
        }
      >
        {restore ? <Undo2 size={16} /> : <Trash2 size={16} />}
        {busy ? "Saving…" : (restore ? "Restore " : "Delete ") + subject}
      </button>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
