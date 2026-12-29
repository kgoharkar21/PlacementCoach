import Link from "next/link";
export default function Missing() {
  return (
    <section className="panel space-y-3">
      <h1 className="text-xl font-bold">Interview or source unavailable</h1>
      <Link prefetch={false} href="/interviews" className="primary">
        Interview history
      </Link>
    </section>
  );
}
