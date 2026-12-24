import Link from "next/link";
export default function Missing() {
  return (
    <section className="panel">
      <h1 className="mb-3 text-xl font-semibold">Resume unavailable</h1>
      <Link prefetch={false} className="text-brand" href="/resumes">
        Back to Resume Library
      </Link>
    </section>
  );
}
