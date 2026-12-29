import Link from "next/link";
import type { Feedback, Run } from "@/lib/interviews";
import { path } from "@/lib/interviews";
import { link } from "@/lib/learning";
import { PracticeItem } from "./practice";
function Points({ label, items }: { label: string; items: string[] }) {
  return (
    <div>
      <dt className="text-sm font-semibold text-muted">{label}</dt>
      <dd>{items.join(", ") || "None identified"}</dd>
    </div>
  );
}
export function Results({ feedback, run }: { feedback: Feedback; run: Run }) {
  const { summary, answers, comparison, suggestions } = feedback;
  return (
    <>
      <section className="panel space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-2xl font-bold">Interview feedback</h2>
            <p>{answers.length} questions answered</p>
          </div>
          <strong className="text-3xl text-brand">{summary.score}/100</strong>
        </div>
        <p className="rounded-xl bg-blue-50 p-4 text-sm">
          AI feedback can be wrong. Use this score for practice only. It cannot predict hiring
          decisions. Verify factual advice before relying on it.
        </p>
        <dl className="grid gap-4 sm:grid-cols-3">
          <Points label="Strongest areas" items={summary.strongest} />
          <Points label="Work on next" items={summary.improve} />
          <Points label="Repeated gaps" items={summary.recurring} />
        </dl>
        <p>{summary.observation}</p>
        <details>
          <summary className={link}>Topic scores and rubric</summary>
          <p className="my-2 text-sm">
            Each answer has five equally weighted criteria. A 0 means missing, incorrect or
            unassessable, 1 means partial and 2 means well supported. The average out of ten is
            scaled to 100 and rounded down. Low confidence calls for independent review.
          </p>
          {Object.entries(summary.topics).map(([t, n]) => (
            <p key={t}>
              {t} · {n}/100
            </p>
          ))}
        </details>
      </section>
      <section className="panel space-y-3">
        <h2 className="text-xl font-bold">Progress over time</h2>
        {comparison ? (
          <>
            <p>
              Previous comparable score{" "}
              <Link prefetch={false} className={link} href={path(comparison.previous_id)}>
                {comparison.previous_score}/100
              </Link>{" "}
              · Change {comparison.change > 0 ? "+" : ""}
              {comparison.change} points
            </p>
            <dl className="grid gap-4 sm:grid-cols-2">
              <Points label="Still below 70" items={comparison.recurring} />
              <Points label="Higher scores on previously weak topics" items={comparison.improved} />
            </dl>
          </>
        ) : (
          <p>No earlier comparable result. Different settings or sources can affect the score.</p>
        )}
        <p className="text-sm text-muted">
          Comparisons require the same role, interview type, difficulty, length, focus, source and
          rubric. Individual questions can vary.
        </p>
      </section>
      <section className="panel space-y-4">
        <h2 className="text-xl font-bold">Answer review</h2>
        {answers.map(({ question: q, review: r, body, resource }, i) => (
          <article
            id={"answer-" + r.answer_id}
            key={r.answer_id}
            className="space-y-3 border-t border-line pt-5"
          >
            <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-muted">
              <span>Question {i + 1} · {q.source}</span>
              <span className="font-semibold">
                {Object.values(r.scores).reduce((sum, score) => sum + score, 0)}/10 ·{" "}
                {r.confidence} confidence
              </span>
            </div>
            <h3 className="font-semibold">{q.text}</h3>
            <p className="rounded-xl bg-slate-50 p-4 whitespace-pre-wrap">
              <strong className="mb-2 block text-sm">Your answer</strong>
              {body}
            </p>
            <dl className="flex flex-wrap gap-3">
              {Object.entries(r.scores).map(([label, value]) => (
                <div key={label} className="rounded-lg bg-blue-50 px-3 py-2 text-sm">
                  <dt>{label}</dt>
                  <dd className="font-bold">{value}/2</dd>
                </div>
              ))}
            </dl>
            <dl className="space-y-3">
              <Points label="Strengths" items={r.strengths} />
              <Points label="Missing or partial" items={r.missing} />
              <Points label="Assessment" items={[r.explanation]} />
              <Points label="Correction or next step" items={[r.correction]} />
              <Points label="One possible revision" items={[r.improved]} />
              <Points label="Practice" items={[r.practice]} />
            </dl>
            {resource && <p className="text-sm text-muted">Approved study note · {resource}</p>}
          </article>
        ))}
      </section>
      <section className="panel">
        <h2 className="text-xl font-bold">Practice suggestions</h2>
        <p className="my-2 text-sm text-muted">
          Choose exercises for your{" "}
          <Link prefetch={false} className={link} href="/learning/practice">
            Interview practice
          </Link>{" "}
          list. Your scheduled plans stay unchanged.
        </p>
        {!suggestions.length && <p>No additional exercises suggested.</p>}
        <div className="divide-y divide-line">
          {suggestions.map((s) => (
            <PracticeItem key={s.answer_id} item={s} id={run.id} />
          ))}
        </div>
      </section>
      <Link prefetch={false} className="primary" href="/interviews/new">
        New interview
      </Link>
    </>
  );
}
