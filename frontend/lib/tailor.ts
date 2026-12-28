import type { labels } from "./jobs";

export const path = "/resume-tailors";
export const link =
  "cursor-pointer text-sm font-semibold text-brand hover:underline disabled:opacity-60";
export const stages = {
  queued: "Waiting to start",
  analyzing: "Checking saved job analysis",
  retrieving: "Checking reviewed evidence",
  matching: "Prioritizing job requirements",
  writing: "Writing your resume",
  validating: "Verifying every claim",
  exporting: "Checking PDF and Word files",
  ready: "Ready",
  failed: "Generation stopped",
};
export type Source = {
  match_id: string;
  resume_id: string;
  resume_version_id: string;
  job_id: string;
  filename: string;
  version_number: number;
  revision: number;
  role: string | null;
  company: string | null;
  created_at: string;
};
export type Run = {
  id: string;
  match_id: string;
  number: number | null;
  stage: keyof typeof stages;
  error_code: string | null;
  created_at: string;
};
export type Layout = { first: string | null; omit: string[] };
export type Entry = Run & { source: Source; edits: Layout };
export type Claim = {
  text: string;
  key: string;
  label: string;
  origin: string;
  pages: number[];
  requirements: string[];
  chunks: string[];
};
export type Preview = {
  run: Entry;
  unlocked: boolean;
  content: {
    blocks: { section: string; claims: Claim[] }[];
    highlights: { lead: string; text: string; keys: string[] }[];
    supported: number;
    validation: "verified";
    changes: string[];
    confirmed_at: string;
    profile_updated_at: string | null;
    requirements: { id: string; text: string; classification: keyof typeof labels }[];
  };
};
export type Quiz = {
  questions: { id: string; text: string; options: { id: string; text: string }[] }[];
};
export type Attempt = { id: string; passed: boolean; score: number; created_at: string };
export type Result = Attempt & {
  unlocked: boolean;
  feedback: { question_id: string; explanation: string; correct: boolean; reference: string }[];
};
export const target = (s: Source) => [s.role, s.company].filter(Boolean).join(" · ") || "Saved job";
export const report = (s: Source) => "/jobs/" + s.job_id + "/analysis/" + s.match_id;
export const stamp = (value: string) => value.slice(0, 16).replace("T", " ") + " UTC";
