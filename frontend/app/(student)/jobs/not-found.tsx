import Link from "next/link";
export default function Missing() {
  return (
    <section className="panel">
      <h1 className="mb-4 font-semibold">Job or report unavailable</h1>
      <Link prefetch={false} href="/jobs" className="text-brand">
        Back to jobs
      </Link>
    </section>
  );
}
