import Link from "next/link";
import { SessionExpiry } from "@/components/student-nav";
import { readPrivate } from "@/lib/resume-server";
import { type Listing, pageNumber } from "@/lib/jobs";
import { type Practice } from "@/lib/interviews";
import { PracticeItem } from "@/components/interviews/practice";
import { link } from "@/lib/learning";
export default async function Exercises({ searchParams }: PageProps<"/learning/practice">) {
  const page = pageNumber((await searchParams).page);
  const { data, expiresAt } = await readPrivate<Listing<Practice>>(
    "interviews/practice?page=" + page,
  );
  return (
    <div className="space-y-5 wrap-anywhere">
      <SessionExpiry expiresAt={expiresAt} />
      <Link prefetch={false} className={link} href="/learning?tab=plans">
        Learning roadmap
      </Link>
      <h1 className="text-3xl font-bold">Interview practice</h1>
      <p>
        These exercises are separate from your study schedule.{" "}
        <Link prefetch={false} className={link} href="/interviews">
          Interview history
        </Link>
      </p>
      <section className="panel divide-y divide-line">
        {!data.items.length && (
          <p>
            {page > 1
              ? "No more exercises."
              : "Add practice from your interview feedback to see it here."}
          </p>
        )}
        {data.items.map((t) => (
          <PracticeItem key={t.answer_id} item={t} id={t.session_id} />
        ))}
      </section>
      <nav className="flex gap-5" aria-label="Practice pages">
        {page > 1 && (
          <Link prefetch={false} className={link} href={"?page=" + (page - 1)}>
            Previous page
          </Link>
        )}
        {data.more && (
          <Link prefetch={false} className={link} href={"?page=" + (page + 1)}>
            Next page
          </Link>
        )}
      </nav>
    </div>
  );
}
