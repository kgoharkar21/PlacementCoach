"use client";
import { useState, useRef } from "react";
import { Download, LockKeyhole, LockKeyholeOpen } from "lucide-react";
import { jobRequest, type Listing } from "@/lib/jobs";
import { link, path, stamp, type Run, type Quiz, type Attempt, type Result } from "@/lib/tailor";

export function Gate({ run, initial }: { run: Run; initial: boolean }) {
  const root = path + "/" + run.id;
  const [unlocked, setUnlocked] = useState(initial);
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const [quiz, setQuiz] = useState<Quiz>(),
    [taking, setTaking] = useState(false);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<Result>();
  const [history, setHistory] = useState<Listing<Attempt>>(),
    [page, setPage] = useState(1);
  const request = useRef("");
  const focus = useRef<HTMLHeadingElement>(null);
  async function action(fn: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await fn();
    } catch (e) {
      setError(
        e instanceof Error && e.name === "Error"
          ? e.message
          : "Could not complete this request. Please retry.",
      );
    } finally {
      setBusy(false);
    }
  }
  async function open(attempt?: string) {
    const questions = quiz || (await jobRequest<Quiz>(root + "/quiz"));
    const previous = attempt ? await jobRequest<Result>(root + "/attempts/" + attempt) : undefined;
    setQuiz(questions);
    setResult(previous);
    setTaking(!previous);
    setAnswers({});
    request.current = "";
    if (previous) setUnlocked(previous.unlocked);
    requestAnimationFrame(() => focus.current?.focus());
  }
  async function submit() {
    request.current ||= crypto.randomUUID();
    const body = {
      request_id: request.current,
      answers: quiz!.questions.map((q) => ({ question_id: q.id, option_id: answers[q.id] })),
    };
    const result = await jobRequest<Result>(root + "/attempts", "POST", body);
    setResult(result);
    setUnlocked(result.unlocked);
    setTaking(false);
    setHistory(undefined);
    requestAnimationFrame(() => focus.current?.focus());
  }
  async function list(n: number) {
    const data = await jobRequest<Listing<Attempt>>(root + "/attempts?page=" + n);
    setHistory(data);
    setPage(n);
  }
  async function download(fmt: "pdf" | "docx") {
    const response = await fetch("/api/v1" + root + "/download/" + fmt, {
      cache: "no-store",
      signal: AbortSignal.timeout(30000),
    });
    if (response.status === 401) {
      window.location.replace("/login?notice=expired");
      return;
    }
    if (response.status === 403) setUnlocked(false);
    if (!response.ok || !response.headers.get("content-disposition")?.startsWith("attachment"))
      throw new Error(
        (await response.json().catch(() => null))?.message || "File unavailable. Please retry.",
      );
    const file = await response.blob();
    if (!file.size) throw new Error("Empty file. Please retry.");
    const anchor = document.createElement("a");
    anchor.href = URL.createObjectURL(file);
    anchor.download = "resume-v" + run.number + "." + fmt;
    anchor.click();
    window.setTimeout(() => URL.revokeObjectURL(anchor.href), 1000);
  }
  return (
    <section className="panel space-y-4">
      <h2 className="flex items-center gap-2 text-lg font-bold">
        {unlocked ? <LockKeyholeOpen size={19} /> : <LockKeyhole size={19} />}
        {unlocked ? "Downloads unlocked" : "Downloads locked"}
      </h2>
      {unlocked ? (
        <div className="flex flex-wrap gap-2">
          {(["pdf", "docx"] as const).map((fmt) => (
            <button
              key={fmt}
              disabled={busy}
              className="primary"
              onClick={() => action(() => download(fmt))}
            >
              <Download size={16} /> {fmt.toUpperCase()}
            </button>
          ))}
        </div>
      ) : (
        <p className="text-sm text-muted">
          Score at least 4 out of 5 on this version’s quiz to download PDF and DOCX. You can retake
          it as often as you need. The lock limits downloads only. The preview can still be copied
          or captured.
        </p>
      )}
      {(taking || result) && (
        <h3 ref={focus} tabIndex={-1} className="font-bold" aria-live="polite">
          {result
            ? result.score + "/5 · " + (result.passed ? "Passed" : "Try again")
            : "Resume quiz"}
        </h3>
      )}
      {result && !result.passed && unlocked && (
        <p className="text-sm text-muted">A passing attempt keeps this version unlocked.</p>
      )}
      {taking && quiz && (
        <form
          className="space-y-5"
          onSubmit={(e) => {
            e.preventDefault();
            void action(submit);
          }}
        >
          <p className="text-sm text-muted" aria-live="polite">
            {Object.keys(answers).length} of 5 answered
          </p>
          {quiz.questions.map((q, i) => (
            <fieldset key={q.id} disabled={busy} className="min-w-0 space-y-1 text-sm">
              <legend className="mb-2 font-semibold">
                {i + 1}. {q.text}
              </legend>
              {q.options.map((o) => (
                <label
                  key={o.id}
                  className="flex cursor-pointer items-start gap-2 rounded-lg border border-line p-2 has-checked:border-brand has-checked:bg-blue-50"
                >
                  <input
                    type="radio"
                    name={q.id}
                    required
                    checked={answers[q.id] === o.id}
                    onChange={() => {
                      request.current = "";
                      setAnswers({ ...answers, [q.id]: o.id });
                    }}
                    className="mt-1"
                  />
                  {o.text}
                </label>
              ))}
            </fieldset>
          ))}
          <button className="primary" disabled={busy}>
            {busy ? "Submitting…" : "Submit answers"}
          </button>
        </form>
      )}
      {result && (
        <ol className="space-y-4 text-sm">
          {result.feedback.map((f, i) => (
            <li key={f.question_id}>
              <p className="font-semibold">
                {i + 1}. {quiz?.questions.find((q) => q.id === f.question_id)?.text}
              </p>
              <p className={f.correct ? "text-emerald-800" : "text-amber-800"}>
                {f.correct ? "Correct" : "Incorrect"} · {f.reference}
              </p>
              <p>{f.explanation}</p>
            </li>
          ))}
        </ol>
      )}
      {!taking && (
        <>
          <button className="primary" disabled={busy} onClick={() => action(() => open())}>
            {result || unlocked ? "Retake quiz" : "Take five-question quiz"}
          </button>
          <p className="text-xs text-muted">
            This checks your understanding of the resume. It does not certify your skills.
          </p>
          <button
            disabled={busy}
            className={link}
            onClick={() => (history ? setHistory(undefined) : action(() => list(1)))}
          >
            {history ? "Hide attempts" : "View attempt history"}
          </button>
          {history && (
            <div className="space-y-2">
              {!history.items.length && <p>No attempts yet.</p>}
              {history.items.map((a) => (
                <button
                  disabled={busy}
                  className={"block text-left " + link}
                  key={a.id}
                  onClick={() => action(() => open(a.id))}
                >
                  {a.score}/5 · {a.passed ? "Passed" : "Failed"} · {stamp(a.created_at)}
                </button>
              ))}
              <div className="flex gap-4">
                {page > 1 && (
                  <button
                    className={link}
                    disabled={busy}
                    onClick={() => action(() => list(page - 1))}
                  >
                    Previous
                  </button>
                )}
                {history.more && (
                  <button
                    disabled={busy}
                    className={link}
                    onClick={() => action(() => list(page + 1))}
                  >
                    Next
                  </button>
                )}
              </div>
            </div>
          )}
        </>
      )}
      {busy && (
        <p className="text-sm text-muted" role="status">
          Working…
        </p>
      )}
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </section>
  );
}
