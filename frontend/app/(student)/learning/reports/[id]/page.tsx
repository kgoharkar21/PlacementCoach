import { SessionExpiry } from "@/components/student-nav";
import { identifier, readPrivate } from "@/lib/resume-server";
import type { Gaps } from "@/lib/learning";
import { GapReview } from "@/components/learning/gaps";
export default async function Page({ params }: PageProps<"/learning/reports/[id]">) {
  const { data, expiresAt } = await readPrivate<Gaps>(
    "learning/reports/" + identifier((await params).id),
  );
  return (
    <>
      <SessionExpiry expiresAt={expiresAt} />
      <GapReview initial={data} />
    </>
  );
}
