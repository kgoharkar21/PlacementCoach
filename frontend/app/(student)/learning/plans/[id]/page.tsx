import { SessionExpiry } from "@/components/student-nav";
import { identifier, readPrivate } from "@/lib/resume-server";
import type { Roadmap } from "@/lib/learning";
import { PlanReview } from "@/components/learning/plan";
export default async function Page({ params }: PageProps<"/learning/plans/[id]">) {
  const { data, expiresAt } = await readPrivate<Roadmap>(
    "learning/plans/" + identifier((await params).id),
  );
  return (
    <>
      <SessionExpiry expiresAt={expiresAt} />
      <PlanReview initial={data} />
    </>
  );
}
