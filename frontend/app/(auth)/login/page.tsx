import { AuthForm } from "@/components/auth-form";
export const metadata = { title: "Sign in | CareerPilot AI" };
export default async function Login({ searchParams }: PageProps<"/login">) {
  const { notice } = await searchParams;
  const message =
    notice === "registered"
      ? "Account created. Sign in to continue."
      : notice === "expired"
        ? "Your session has expired. Please sign in again."
        : notice === "required"
          ? "Sign in to open your workspace."
          : notice === "logout"
            ? "You’ve signed out."
            : undefined;
  return <AuthForm message={message} />;
}
