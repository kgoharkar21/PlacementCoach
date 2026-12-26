export type Job = {
  id: string;
  revision: number;
  company: string | null;
  role: string | null;
  location: string | null;
  source_url: string | null;
  description_text: string;
  created_at: string;
};
export const stages = {
  queued: "Queued",
  analyzing: "Analyzing job description",
  retrieving: "Retrieving resume evidence",
  matching: "Matching requirements",
  validating: "Validating and saving report",
  completed: "Completed",
  needs_review: "Needs review",
  failed: "Analysis failed",
};
export type Run = {
  id: string;
  job_id: string;
  revision: number;
  resume_id: string;
  resume_version_id: string;
  version_number: number;
  filename: string;
  status: keyof typeof stages;
  error_code: string | null;
  created_at: string;
  completed_at: string | null;
  analysis_version: string;
};
export type Listing<T> = { items: T[]; more: boolean };
export type Summary = Omit<Job, "description_text" | "source_url"> & { latest: Run | null };
export const labels = {
  matched: "Matched",
  partial: "Partially matched",
  unverified: "Unverified",
  missing: "Confirmed missing",
};
type Requirement = {
  id: string;
  text: string;
  source: string;
  category: string;
  importance: string;
  review: string;
};
type Evidence = {
  key: string;
  section: string;
  entry: string | null;
  origin: string;
  text: string;
  citation: {
    document_id: string;
    chunk_id: string;
    section: string | null;
    page_number: number | null;
  } | null;
};
export type Finding = {
  requirement: Requirement;
  classification: keyof typeof labels;
  explanation: string;
  evidence: Evidence[];
  recommendation: string;
  clarification_required: boolean;
  confirmed_missing_at: string | null;
};
export type Detail = Run & {
  review_fields: Record<string, string[]>;
  jd_snapshot: Job;
  confirmed_at: string;
  profile_updated_at: string | null;
  result: {
    overview: {
      role: string | null;
      company: string | null;
      summary: string;
      keywords: string[];
      requirements: Requirement[];
    };
    findings: Finding[];
  } | null;
};

export const reportPath = (run: Run) => "/jobs/" + run.job_id + "/analysis/" + run.id;
export const matchPath = (run: Run) => "/jobs/" + run.job_id + "/matches/" + run.id;
export const pageNumber = (input: unknown) =>
  Math.min(1000000, Math.max(1, Math.floor(Number(input)) || 1));

export async function jobRequest<T>(
  path: string,
  method = "GET",
  data?: object,
  signal?: AbortSignal,
): Promise<T> {
  const upload = data instanceof FormData;
  const response = await fetch("/api/v1" + path, {
    method,
    headers: upload
      ? { "X-CareerPilot": "1" }
      : { "Content-Type": "application/json", "X-CareerPilot": "1" },
    cache: "no-store",
    body: upload ? data : data ? JSON.stringify(data) : undefined,
    signal: signal
      ? AbortSignal.any([signal, AbortSignal.timeout(15000)])
      : AbortSignal.timeout(upload || path === "/learning/materials" ? 90000 : 20000),
  });
  if (response.status === 401) window.location.replace("/login?notice=expired");
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(error?.message || "Unable to complete this request. Try again.");
  }
  return response.status === 204 ? (undefined as T) : response.json();
}
