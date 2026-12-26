"use client";
export default function Recovery({ reset }: { reset: () => void }) {
  return (
    <section className="panel space-y-3">
      <h1 className="text-xl font-bold">Unable to load learning records</h1>
      <button className="primary" onClick={reset}>
        Try again
      </button>
    </section>
  );
}
