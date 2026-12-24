import { FileText } from "lucide-react";
import { type Version, versionPath } from "@/lib/resumes";
export const statuses = {
  needs_review: "Needs review",
  ready: "Ready",
  failed: "Extraction failed",
};
export function VersionInfo({
  row,
  count,
  disabled,
}: {
  row: Version;
  count?: number;
  disabled?: boolean;
}) {
  const date = new Date(row.uploaded_at);
  return (
    <div className="flex min-w-0 flex-1 items-start gap-3">
      <div className="rounded-xl bg-blue-50 p-3 text-brand">
        <FileText size={22} />
      </div>
      <div className="min-w-0">
        <h2 className="font-semibold wrap-anywhere">
          {disabled ? (
            row.filename
          ) : (
            <a className="hover:text-brand hover:underline" href={versionPath(row)}>
              {row.filename}
            </a>
          )}
        </h2>
        <p className="my-1.5 text-sm text-muted">
          Version {row.number} ·{" "}
          <time dateTime={row.uploaded_at}>
            {date.toISOString().slice(0, 16).replace("T", " ")} UTC
          </time>
          {count !== undefined && " · " + count + (count === 1 ? " version" : " versions")}
        </p>
        <span
          className={
            "inline-flex rounded-full px-2.5 py-1 text-xs font-semibold " +
            (row.status === "ready"
              ? "bg-emerald-50 text-emerald-800"
              : row.status === "failed"
                ? "bg-rose-50 text-rose-800"
                : "bg-amber-50 text-amber-900")
          }
        >
          {disabled ? "In trash" : statuses[row.status]}
        </span>
      </div>
    </div>
  );
}
