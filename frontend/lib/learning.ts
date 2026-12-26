import type { Finding } from "./jobs";

export type Source = {
  id: string;
  job_id: string;
  resume_version_id: string;
  filename: string;
  version_number: number;
  role: string | null;
  company: string | null;
  created_at: string;
};
export type Topic = {
  requirement_id: string;
  skill: string;
  importance: string;
  priority: "high" | "medium" | "low";
  score: number;
  prerequisites: string[];
  confirmed: boolean;
};
export type Gaps = {
  source: Source;
  goal: string;
  findings: Finding[];
  answers: Record<
    string,
    { answer: "learn" | "have" | "unsure"; created_at: string; source: string }
  >;
  clarification_id: number;
  topics: Topic[];
  today: string;
  latest_plan_id: string | null;
  materials: string[];
};
export type Preferences = {
  goal: string;
  start: string;
  target: string;
  minutes: number;
  days: number[];
};
export type Plan = {
  id: string;
  parent_id: string | null;
  revision: number;
  created_at: string;
  job_match_id: string;
  preferences: Preferences;
  status: "draft" | "active" | "completed" | "archived";
  stage: "queued" | "analyzing" | "retrieving" | "planning" | "validating" | "ready" | "failed";
  error_code: string | null;
};
export type Stats = {
  total: number;
  completed: number;
  in_progress: number;
  percent: number;
  overdue: number;
  minutes: number;
};
export type Task = {
  id: string;
  status: "not_started" | "in_progress" | "completed" | "dismissed";
  completed_at: string | null;
  details: {
    title: string;
    description: string;
    minutes: number;
    due: string;
    topic: Topic;
    activity: string;
    criteria: string;
    objective: string;
    origin: "generated" | "edited" | "student";
    resource_type: string;
    resource: { title: string; excerpt: string; chunk_id: string; document_id: string } | null;
  };
};
export type Roadmap = {
  plan: Plan;
  source: Source;
  title: string;
  progress: Stats;
  weeks: {
    number: number;
    objective: string;
    skills: string[];
    outcome: string;
    progress: Stats;
    tasks: Task[];
  }[];
  dismissed: Task[];
  today: string;
};

export const days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
export const link =
  "cursor-pointer text-sm font-semibold text-brand hover:underline disabled:opacity-50";
export const planPath = (id: string) => "/learning/plans/" + id;
export const reportPath = (id: string) => "/learning/reports/" + id;
export const matchLink = (s: Source) => "/jobs/" + s.job_id + "/analysis/" + s.id;
export const sourceLabel = (s: Source) =>
  [s.role || "Job match", s.company].filter(Boolean).join(" · ");
export const stamp = (s: string) => s.slice(0, 16).replace("T", " ") + " UTC";
