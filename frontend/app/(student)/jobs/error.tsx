"use client";
export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <section className="panel">
      <h1 className="mb-4 font-semibold">We couldn’t load Job Matcher</h1>
      <button className="primary" onClick={reset}>
        Try again
      </button>
    </section>
  );
}
