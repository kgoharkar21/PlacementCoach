import Link from "next/link";

export function Brand() {
  return (
    <Link
      href="/"
      className="inline-flex items-center gap-2.5 text-xl font-bold tracking-[-.045em]"
      aria-label="CareerPilot AI system status"
    >
      <svg width="38" height="38" viewBox="0 0 40 40" aria-hidden="true">
        <rect width="40" height="40" rx="12" fill="#245ced" />
        <path d="m7 18 26-10-10 25-5-10 9-10-12 8z" fill="white" />
        <path d="m15 21 12-8-9 10-2 5z" fill="#afceff" />
      </svg>
      <span>
        CareerPilot <span className="text-brand">AI</span>
      </span>
    </Link>
  );
}
