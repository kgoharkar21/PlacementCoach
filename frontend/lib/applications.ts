export const statuses = [
  "Interested",
  "Preparing",
  "Applied",
  "Online Assessment",
  "Interview",
  "Offer",
  "Rejected",
] as const;
export type Stage = (typeof statuses)[number];
export type Page<T> = { items: T[]; more: boolean };
export type Totals = {
  total: number;
  active: number;
  interviews: number;
  offers: number;
  rejected: number;
  upcoming: number;
  overdue: number;
  nearest: string | null;
  today: string;
};
export type Item = {
  id: string;
  company: string;
  role: string;
  status: Stage;
  revision: number;
  applied_at: string | null;
  deadline: string | null;
  next_action: string;
  next_date: string | null;
};
export type Application = Item & {
  notes: string;
  rounds: { name: string; scheduled: string | null }[];
  job_id: string | null;
  version_id: string | null;
  updated_at: string;
};
export type Overview = Page<Item> & { summary: Totals };
export type Activity = {
  id: string;
  event_type: string;
  details: string[];
  created_at: string;
};
export type Choice = { id: string; label: string; job_id: string | null };
export type Review = {
  run: { id: string; status: string };
  suggestion: null | {
    priority: string;
    title: string;
    explanation: string;
    action: string;
    facts: string[];
    module: string | null;
  };
};
export const root = "/applications";
