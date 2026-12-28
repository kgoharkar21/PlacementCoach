"use client";

export default function Recovery({ reset }: { reset: () => void }) {
  return (
    <section className="panel space-y-3">
      <h1 className="text-xl font-bold">Couldn’t load your tailored resumes</h1>
      <p role="alert">Check your connection and try again.</p>
      <button className="primary" onClick={reset}>
        Try again
      </button>
    </section>
  );
}
