export type Version = {
  id: string;
  resume_id: string;
  filename: string;
  number: number;
  uploaded_at: string;
  corrected_at: string | null;
  confirmed_at: string | null;
  deleted_at: string | null;
  status: "needs_review" | "failed" | "ready";
  size_bytes: number;
};
export type Library = {
  items: { id: string; version_count: number; latest: Version }[];
  page: number;
  page_size: number;
  total: number;
};
export type UploadLimits = {
  max_bytes: number;
  max_pages: number;
};
export const groups = {
  education: ["institution", "degree", "branch", "start_date", "end_date", "grade"],
  experience: [
    "organization",
    "role",
    "start_date",
    "end_date",
    "responsibilities",
    "achievements",
  ],
  projects: ["title", "description", "technologies", "contributions", "achievements"],
  certifications: ["name", "issuer", "date"],
} as const;
export const contact = ["full_name", "email", "phone", "location", "summary"] as const;
export const lists = [
  "professional_links",
  "technical_skills",
  "programming_languages",
  "frameworks_tools",
  "other_skills",
  "achievements",
] as const;
export type Group = keyof typeof groups;
export type Row = Record<string, string | null>;
export type Fields = Record<(typeof contact)[number], string | null> &
  Record<(typeof lists)[number], string[]> &
  Record<Group, Row[]>;
export type Detail = Version & {
  pages: { page: number; text: string; normalized: string }[];
  extraction: {
    page_count: number;
    insufficient_text: boolean;
    evidence: Record<string, number[]>;
  };
  parsed: Fields;
  corrections: Fields | null;
};
export function versionPath(row: Version) {
  return "/resumes/" + row.resume_id + "/versions/" + row.id;
}
export async function change(path: string, method: "POST" | "PUT" | "DELETE", payload?: object) {
  const response = await fetch("/api/v1" + path, {
    method,
    headers: { "X-CareerPilot": "1", "Content-Type": "application/json" },
    body: payload ? JSON.stringify(payload) : undefined,
    signal: AbortSignal.timeout(20000),
  });
  if (response.status === 401) window.location.replace("/login?notice=expired");
  if (!response.ok) {
    const result = await response.json().catch(() => null);
    throw new Error(
      result?.code === "invalid_request"
        ? "Check your email, phone, field lengths and any empty entries."
        : result?.message || "Unable to save changes.",
    );
  }
  return response;
}
