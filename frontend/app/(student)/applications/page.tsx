import { Tracker } from "@/components/applications/overview";
import { SessionExpiry } from "@/components/student-nav";
import { requireProfile } from "@/lib/server-api";

export const metadata = { title: "Application Tracker | CareerPilot AI" };
export default async function Screen() {
  const { expiresAt } = await requireProfile();

  return (
    <>
      <SessionExpiry expiresAt={expiresAt} />
      <Tracker />
    </>
  );
}
