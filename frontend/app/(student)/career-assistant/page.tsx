import { Assistant } from "@/components/career-assistant";
import { SessionExpiry } from "@/components/student-nav";
import { requireProfile } from "@/lib/server-api";
import { notFound } from "next/navigation";
export const metadata = { title: "AI Career Assistant | CareerPilot AI" };
export default async function Screen({
  searchParams,
}: PageProps<"/career-assistant">) {
  const { expiresAt } = await requireProfile();
  const id = (await searchParams).thread;
  if (
    id !== undefined &&
    (typeof id !== "string" || !/^[a-f0-9-]{36}$/.test(id))
  )
    notFound();
  return (
    <>
      <SessionExpiry expiresAt={expiresAt} />
      <Assistant id={id} />
    </>
  );
}
