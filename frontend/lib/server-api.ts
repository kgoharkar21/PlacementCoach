import "server-only";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import type { StudentProfile } from "./student";

const cookieName = "__Host-careerpilot";

export async function callApi(path: string, init: RequestInit = {}) {
  const origin = process.env.API_INTERNAL_URL || process.env.NEXT_PUBLIC_API_BASE_URL;
  if (!origin || !/^https?:\/\/[^/?#@]+\/?$/.test(origin) || new URL(origin).origin !== origin.replace(/\/$/, ""))
    throw new Error("Invalid API origin");
  const token = (await cookies()).get(cookieName)?.value;
  const headers = new Headers(init.headers);
  if (path !== "health" && token && /^[A-Za-z0-9_-]{43}$/.test(token)) headers.set("cookie", cookieName + "=" + token);
  return fetch(new URL("/api/v1/" + path, origin), {
    ...init,
    headers,
    cache: "no-store",
    redirect: "error",
    signal: AbortSignal.timeout(path.startsWith("resumes") || path === "jobs/pdf" || path === "learning/materials" ? 90000 : 10000),
  });
}

export async function requireProfile(): Promise<{ profile: StudentProfile; expiresAt: number }> {
  if (!(await cookies()).has(cookieName)) redirect("/login?notice=required");
  const result = await callApi("profile/me");
  if (result.status === 401) redirect("/login?notice=expired");
  if (!result.ok) throw new Error("Profile service unavailable");
  const expiresAt = Number(result.headers.get("x-session-expires"));
  if (!expiresAt) throw new Error("Missing session expiry");
  return { profile: await result.json(), expiresAt };
}
