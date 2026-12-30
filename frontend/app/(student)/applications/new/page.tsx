import { Editor } from "@/components/applications/editor";
import Link from "next/link";
import { SessionExpiry } from "@/components/student-nav";
import { requireProfile } from "@/lib/server-api";

export const metadata = { title: "Application Tracker | CareerPilot AI" };
export default async function Screen() {
  const { expiresAt } = await requireProfile();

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
      <Editor />
    </>
  );
}
