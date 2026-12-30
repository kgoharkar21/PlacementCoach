import { Detail } from "@/components/applications/detail";
import Link from "next/link";
import { SessionExpiry } from "@/components/student-nav";
import { requireProfile } from "@/lib/server-api";
import { notFound } from "next/navigation";
export const metadata = { title: "Application Tracker | CareerPilot AI" };
export default async function Screen({
  params,
}: PageProps<"/applications/[id]">) {
  const { expiresAt } = await requireProfile();
  const { id } = await params;
  if (!/^[a-f0-9-]{36}$/.test(id)) notFound();
  return (
    <>
      <SessionExpiry expiresAt={expiresAt} />
      <Link
        prefetch={false}
        className="mb-4 inline-block text-sm font-semibold text-brand"
        href="/applications"
      >
        ← All applications
      </Link>
      <Detail id={id} />
    </>
  );
}
