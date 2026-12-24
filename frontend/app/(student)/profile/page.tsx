import { requireProfile } from "@/lib/server-api";
import { ProfileForm } from "@/components/profile-form";
import { SessionExpiry } from "@/components/student-nav";
export const metadata = { title: "My profile | CareerPilot AI" };
export default async function ProfilePage({ searchParams }: PageProps<"/profile">) {
  const [{ profile, expiresAt }, query] = await Promise.all([requireProfile(), searchParams]);
  return (
    <>
      <SessionExpiry expiresAt={expiresAt} />
      <ProfileForm initial={profile} welcome={query.welcome === "1"} />
    </>
  );
}
