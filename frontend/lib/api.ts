const base = process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/+$/, "");

export const healthUrl = base ? base + "/api/v1/health" : undefined;
export const docsUrl = base ? base + "/docs" : undefined;
export type Health = { backend: "running"; database: "connected" | "unavailable" };

export async function fetchHealth(signal: AbortSignal): Promise<Health> {
  if (!healthUrl) throw new Error("Missing API configuration");
  const response = await fetch(healthUrl, { cache: "no-store", signal });
  if (!response.ok) throw new Error("Health request failed");
  const data: unknown = await response.json();
  if (
    !data ||
    typeof data !== "object" ||
    !("backend" in data) ||
    data.backend !== "running" ||
    !("database" in data) ||
    (data.database !== "connected" && data.database !== "unavailable")
  )
    throw new Error("Invalid health response");
  return { backend: data.backend, database: data.database };
}
