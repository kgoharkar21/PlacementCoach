"use client";
export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <section className="panel">
      <h1 className="mb-4 text-xl font-semibold">We couldn’t load your resumes</h1>
      <button className="primary" onClick={reset}>
        Try again
      </button>
    </section>
  );
}
