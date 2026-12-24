"use client";
export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <section className="panel">
      <h1 className="text-xl font-semibold">We couldn’t load your profile</h1>
      <p className="my-3 text-muted">Check your connection and try again.</p>
      <button className="primary" onClick={reset}>
        Try again
      </button>
    </section>
  );
}
