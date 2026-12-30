"use client";
import { useEffect, useState, useRef, useCallback } from "react";
import { useRouter } from "next/navigation";
import { MessageCircle, Plus, Send } from "lucide-react";
import { Pages, useResource, useWrite } from "./applications/shared";
import { jobRequest } from "@/lib/jobs";
import type { Page } from "@/lib/applications";

const root = "/career-chat/conversations";
type Thread = { id: string; title: string };
type Run = { id: string; status: string; error_code: string | null };
type Source = {
  label: string;
  kind: string;
  id: string;
  chunk_id: string | null;
  document_id: string | null;
  page: number | null;
};
type Turn = {
  id: number;
  role: "user" | "assistant";
  scope: string;
  content: string;
  citations: Source[];
  created_at: string;
};
type History = Page<Turn> & { conversation: Thread; latest: Run | null };
const labels: Record<string, string> = {
  personal: "From your records",
  general: "General career guidance",
  missing: "More information needed",
  conflict: "Check these sources",
  unavailable: "Source unavailable",
};
const url = (id: string) => "/career-assistant?thread=" + id;
const running = (r?: Run | null) =>
  !!r && !["completed", "failed"].includes(r.status);

function Messages({ turns }: { turns: Turn[] }) {
  return (
    <>
      {turns.map((t) => (
        <article
          key={t.id}
          className={
            "rounded-2xl p-4 max-w-[95%] wrap-anywhere " +
            (t.role === "user"
              ? "ml-auto bg-brand text-white"
              : "bg-slate-50 border border-line")
          }
        >
          <h3 className="text-xs font-bold mb-2">
            {t.role === "user" ? "You" : labels[t.scope]}
          </h3>
          <p className="text-sm leading-6 whitespace-pre-wrap">{t.content}</p>
          {t.citations.length > 0 && (
            <ol aria-label="Sources" className="mt-3 space-y-2">
              {t.citations.map((s, i) => {
                const destination: Record<string, string> = {
                  profile: "/profile",
                  resume: "/resumes",
                  job: "/jobs/" + s.id,
                  match: "/learning/reports/" + s.id,
                  plan: "/learning/plans/" + s.id,
                  interview: "/interviews/" + s.id,
                  application: "/applications/" + s.id,
                  summary: "/applications",
                };
                const name = s.label + (s.page ? " · page " + s.page : "");
                return (
                  <li key={i} className="text-xs text-muted">
                    <details>
                      <summary className="cursor-pointer text-brand font-semibold">
                        Source {i + 1} · {name}
                      </summary>
                      <p className="my-1">
                        {s.kind} · {s.id}
                      </p>
                      {s.chunk_id && (
                        <p>
                          Document {s.document_id} · Chunk {s.chunk_id}
                        </p>
                      )}
                      {destination[s.kind] && (
                        <a className="underline" href={destination[s.kind]}>
                          Open source
                        </a>
                      )}
                    </details>
                  </li>
                );
              })}
            </ol>
          )}
        </article>
      ))}
    </>
  );
}

function Chat({
  path,
  initial,
  refresh,
}: {
  path: string;
  initial: History;
  refresh: () => void;
}) {
  const [history, setHistory] = useState(initial);
  const [turns, setTurns] = useState(initial.items);
  const [more, setMore] = useState(initial.more);
  const [run, setRun] = useState(initial.latest);
  const router = useRouter();
  const [problem, setProblem] = useState("");
  const [retry, poll] = useState(0);
  const [draft, setDraft] = useState("");
  const [pending, setPending] = useState("");
  const [loading, setLoading] = useState(false);
  const { write, busy, error } = useWrite();
  const log = useRef<HTMLDivElement>(null);
  const active = running(run);
  const rid = run?.id;
  useEffect(() => {
    if (!active || !rid) return;
    const abort = new AbortController();
    let timer: number;
    let count = 0;
    async function check() {
      try {
        const latest = await jobRequest<Run>(
          "/agent-runs/" + rid,
          "GET",
          undefined,
          abort.signal,
        );
        if (abort.signal.aborted) return;
        if (running(latest)) {
          setRun(latest);
          if (++count >= 120) {
            setProblem("Still waiting for the local model.");
            return;
          }
          timer = window.setTimeout(check, 2000);
        } else {
          const updated = await jobRequest<History>(
            path,
            "GET",
            undefined,
            abort.signal,
          );
          if (abort.signal.aborted) return;
          setHistory(updated);
          setTurns(updated.items);
          setMore(updated.more);
          setPending("");
          setRun(updated.latest);
          refresh();
        }
      } catch {
        if (!abort.signal.aborted)
          setProblem(
            "Could not check this reply. Your question may already be saved.",
          );
      }
    }
    timer = window.setTimeout(check, 700);
    return () => {
      abort.abort();
      clearTimeout(timer);
    };
  }, [rid, active, path, retry, refresh]);
  const last = turns.at(-1);
  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [last?.id, pending]);
  function send(question: string, retry_of?: string) {
    if (!question.trim() || active || busy) return;
    void write<Run>(path + "/messages", { question, retry_of }, (r) => {
      setPending(retry_of ? "" : question);
      setDraft("");
      setProblem("");
      if (!running(r)) {
        window.location.reload();
        return;
      }
      setRun(r);
    });
  }
  async function older() {
    setLoading(true);
    try {
      const next = await jobRequest<History>(path + "?before=" + turns[0].id);
      setTurns([...next.items, ...turns]);
      setMore(next.more);
    } catch {
      setProblem("Could not load earlier messages. Try again.");
    } finally {
      setLoading(false);
    }
  }
  return (
    <section className="panel min-w-0 space-y-4">
      <header className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg font-bold wrap-anywhere">
          {history.conversation.title}
        </h2>
        <button
          className="text-sm text-rose-800"
          disabled={busy}
          onClick={() => {
            if (confirm("Delete this conversation and all its messages?"))
              void write(
                path,
                {},
                () => router.replace("/career-assistant"),
                "DELETE",
              );
          }}
        >
          Delete conversation
        </button>
      </header>
      <div
        className="space-y-4 max-h-[52vh] overflow-y-auto p-1"
        ref={log}
        role="log"
        aria-label="Message history"
        tabIndex={0}
      >
        {more && (
          <button
            disabled={active || loading}
            onClick={older}
            className="text-brand text-sm"
          >
            Load earlier messages
          </button>
        )}
        {!turns.length && !pending && (
          <p className="text-muted text-sm">
            Ask about your skills, a match report or applications that need
            attention.
          </p>
        )}
        <Messages turns={turns} />
        {pending && (
          <p className="text-sm wrap-anywhere text-right">{pending}</p>
        )}
      </div>
      {run && (
        <p role="status" className="text-xs text-muted wrap-anywhere">
          Reply {run.status} · Run {run.id}
        </p>
      )}
      {run?.status === "failed" && last?.role === "user" && (
        <p role="alert" className="error">
          Reply unavailable · {run.error_code}{" "}
          <button
            onClick={() => send(last.content, run.id)}
            disabled={busy}
            className="underline"
          >
            Retry reply
          </button>
        </p>
      )}
      {problem && (
        <p role="alert" className="error">
          {problem}{" "}
          <button
            className="underline"
            onClick={() => {
              setProblem("");
              poll((n) => n + 1);
            }}
          >
            {active ? "Check again" : "Dismiss"}
          </button>
        </p>
      )}
      {error}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          send(draft);
        }}
        className="space-y-3 border-t border-line pt-4"
      >
        <label className="field-label">
          Career question
          <textarea
            className="field"
            required
            rows={3}
            maxLength={500}
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            disabled={active || busy}
            placeholder="What should I prepare next?"
          />
        </label>
        <button
          className="primary"
          disabled={!draft.trim() || active || busy || loading}
        >
          <Send size={16} />
          {active || busy ? "Waiting for reply…" : "Send question"}
        </button>
      </form>
    </section>
  );
}
function OpenChat({ id, refresh }: { id: string; refresh: () => void }) {
  const path = root + "/" + id;
  const { data, notice } = useResource<History>(path);
  return data ? <Chat path={path} initial={data} refresh={refresh} /> : notice;
}
function Library({ id }: { id?: string }) {
  const [page, go] = useState(1);
  const { data, notice } = useResource<Page<Thread>>(root + "?page=" + page);
  const { busy, write, error } = useWrite();
  return (
    <aside className="panel min-w-0 space-y-4">
      <button
        className="primary"
        disabled={busy}
        onClick={() =>
          write<Thread>(root, {}, (r) => window.location.assign(url(r.id)))
        }
      >
        {" "}
        <Plus size={16} />
        New conversation
      </button>
      {error}
      <h2 className="font-semibold">Conversations</h2>
      {notice}
      {data && !data.items.length && (
        <p className="text-sm text-muted">No conversations yet.</p>
      )}
      <div className="space-y-1 max-h-56 lg:max-h-[52vh] overflow-auto p-1">
        {data?.items.map((t) => (
          <a
            key={t.id}
            aria-current={id === t.id ? "page" : undefined}
            className="block text-sm p-2 rounded-lg hover:bg-blue-50 aria-[current=page]:bg-blue-50 aria-[current=page]:text-brand wrap-anywhere"
            href={url(t.id)}
          >
            {t.title}
          </a>
        ))}
      </div>
      {data && <Pages page={page} more={data.more} go={go} />}
    </aside>
  );
}
export function Assistant({ id }: { id?: string }) {
  const [revision, setRevision] = useState(0);
  const refresh = useCallback(() => setRevision((x) => x + 1), []);
  return (
    <div className="space-y-5">
      <h1 className="font-bold text-3xl">AI Career Assistant</h1>
      <p className="text-muted text-sm max-w-3xl">
        Private chat · Answers can use your profile, confirmed resumes, jobs,
        reports, learning plans, approved notes, interviews and applications.
        Check cited records. General guidance can be wrong. Chat cannot change
        records or contact anyone.
      </p>
      <div className="grid lg:grid-cols-[20rem_minmax(0,1fr)] gap-5 items-start">
        <Library key={String(id) + revision} id={id} />
        {id ? (
          <OpenChat key={id} id={id} refresh={refresh} />
        ) : (
          <section className="panel space-y-3">
            <MessageCircle className="text-brand" />
            <h2 className="font-bold text-xl">
              What would you like to work on?
            </h2>
            <p className="text-muted">
              Start a new conversation or open one from your history.
            </p>
          </section>
        )}
      </div>
    </div>
  );
}
