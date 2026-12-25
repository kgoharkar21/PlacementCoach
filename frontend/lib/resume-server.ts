import "server-only";
import { notFound, redirect } from "next/navigation";
import { cookies } from "next/headers";
import { callApi } from "./server-api";

export function identifier(value: unknown) {
  if (typeof value !== "string" || !/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/.test(value))
    notFound();
  return value;
}
export async function readResume<T>(suffix: string): Promise<{ data: T; expiresAt: number }> {
  return readPrivate<T>("resumes" + suffix);
}
export async function readPrivate<T>(path: string): Promise<{ data: T; expiresAt: number }> {
  if (!(await cookies()).has("__Host-careerpilot")) redirect("/login?notice=required");
  const response = await callApi(path);
  if (response.status === 401) redirect("/login?notice=expired");
  if (response.status === 404) notFound();
  const expiresAt = Number(response.headers.get("x-session-expires"));
  if (!response.ok || !expiresAt) throw new Error("Private service unavailable");
  return { data: await response.json(), expiresAt };
}
