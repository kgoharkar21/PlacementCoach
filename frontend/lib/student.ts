export type StudentProfile = {
  full_name: string;
  updated_at: string;
  email: string;
  phone: string | null;
  college: string | null;
  degree: string | null;
  branch: string | null;
  graduation_year: number | null;
  technical_skills: string[];
  career_interests: string[];
  target_roles: string[];
  preferred_locations: string[];
  completion: { completed: number; total: number; percent: number };
};

export async function submit(
  path: "auth/register" | "auth/login" | "auth/logout" | "profile/me",
  data: object = {},
) {
  const result = await fetch("/api/v1/" + path, {
    method: path === "profile/me" ? "PUT" : "POST",
    headers: { "Content-Type": "application/json", "X-CareerPilot": "1" },
    cache: "no-store",
    body: JSON.stringify(data),
    signal: AbortSignal.timeout(12000),
  });
  if (result.status === 401 && !path.startsWith("auth/login")) {
    window.location.replace("/login?notice=expired");
    throw new Error("Please sign in again.");
  }
  if (!result.ok) {
    const error = await result.json().catch(() => null);
    throw new Error(error?.message || "Unable to save changes. Please try again.");
  }
  return result;
}

export function errorMessage(error: unknown) {
  return error instanceof Error && !(error instanceof TypeError || error instanceof DOMException)
    ? error.message
    : "Unable to reach the service. Please try again.";
}
