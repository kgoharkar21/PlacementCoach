export const kinds = {
  technical: "Technical",
  hr: "HR and behavioral",
  mixed: "Mixed",
  project: "Project-based",
} as const;
export type Run = {
  id: string;
  run_id: string;
  role: string;
  kind: keyof typeof kinds;
  difficulty: "beginner" | "intermediate" | "advanced";
  focus: string[];
  match_id: string | null;
  count: number;
  current_index: number;
  evaluated: number;
  stage: string;
  status: "creating" | "in_progress" | "evaluating" | "failed" | "abandoned" | "completed";
  created_at: string;
  context_note: string | null;
  score: number | null;
  error_code: string | null;
  rubric: string;
};
type Question = {
  id: string;
  text: string;
  topic: string;
  source: string;
  category: Exclude<Run["kind"], "mixed">;
};
export type SessionView = { run: Run; question: Question | null };
export type Suggestion = {
  answer_id: string;
  topic: string;
  instruction: string;
  plan_id: string | null;
  status: "pending" | "existing" | "accepted" | "dismissed" | "completed";
};
export type Practice = Pick<Suggestion, "answer_id" | "topic" | "instruction"> & {
  session_id: string;
  status: "accepted" | "completed";
};
export type Feedback = {
  summary: {
    score: number;
    strongest: string[];
    improve: string[];
    recurring: string[];
    observation: string;
    topics: Record<string, number>;
  };
  answers: {
    question: Question;
    body: string;
    resource: string | null;
    review: {
      answer_id: string;
      scores: Record<string, number>;
      confidence: "low" | "medium";
      strengths: string[];
      missing: string[];
      explanation: string;
      correction: string;
      improved: string;
      practice: string;
    };
  }[];
  comparison: {
    previous_id: string;
    previous_score: number;
    change: number;
    recurring: string[];
    improved: string[];
  } | null;
  suggestions: Suggestion[];
};
export const path = (id: string) => "/interviews/" + id;
