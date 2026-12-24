import type { StudentProfile } from "@/lib/student";
export function Completion({ value }: { value: StudentProfile["completion"] }) {
  return (
    <div className="min-w-52">
      <div className="flex justify-between gap-3 text-sm font-semibold">
        <span>Profile completion</span>
        <span className="text-brand">{value.percent}%</span>
      </div>
      <div
        role="progressbar"
        aria-label="Profile completion"
        aria-valuenow={value.percent}
        className="mt-2 h-2 overflow-hidden rounded-full bg-blue-100"
      >
        <div className="h-full rounded-full bg-brand" style={{ width: value.percent + "%" }} />
      </div>
      <p className="mt-2 text-xs text-muted">
        {value.completed} of {value.total} fields filled · Phone excluded
      </p>
    </div>
  );
}
