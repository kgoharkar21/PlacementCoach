import Link from "next/link";
import { SessionExpiry } from "@/components/student-nav";
import { readPrivate } from "@/lib/resume-server";
import { requireProfile } from "@/lib/server-api";
import { pageNumber, type Listing } from "@/lib/jobs";
import { type Source, link } from "@/lib/learning";
import { Setup } from "@/components/interviews/setup";

export default async function New({ searchParams }: PageProps<"/interviews/new">) {
  const page = pageNumber((await searchParams).page);
  const [{ profile, expiresAt }, { data }] = await Promise.all([
    requireProfile(),
    readPrivate<Listing<Source>>("learning/reports?page=" + page),
  ]);
  return (
    <div className="mx-auto max-w-3xl space-y-5 wrap-anywhere">
      <SessionExpiry expiresAt={expiresAt} />
      <Link prefetch={false} className={link} href="/interviews">
        Interview Coach
      </Link>
      <h1 className="text-3xl font-bold">New interview</h1>
      <Setup
        roles={profile.target_roles}
        skills={profile.technical_skills}
        updated={profile.updated_at}
        reports={data.items}
        more={data.more}
        page={page}
      />
    </div>
  );
}
