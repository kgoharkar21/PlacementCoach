import Link from "next/link";

export default function Missing() {
  return (
    <section className="panel space-y-3">
      <h1 className="text-xl font-bold">Tailored resume unavailable</h1>
      <Link prefetch={false} className="text-brand" href="/resume-tailor">
        All tailored versions
      </Link>
    </section>
  );
}
