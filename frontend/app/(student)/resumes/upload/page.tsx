import { SessionExpiry } from "@/components/student-nav";
import { Upload } from "@/components/resumes/upload";
import { identifier, readResume } from "@/lib/resume-server";
import type { UploadLimits } from "@/lib/resumes";
export default async function UploadPage({ searchParams }: PageProps<"/resumes/upload">) {
  const value = (await searchParams).resumeId;
  const id = value === undefined ? undefined : identifier(value);
  const { data, expiresAt } = await readResume<UploadLimits>("/limits" + (id ? "?rid=" + id : ""));
  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <SessionExpiry expiresAt={expiresAt} />
      <a className="text-sm font-semibold text-brand" href={id ? "/resumes/" + id : "/resumes"}>
        ← {id ? "Version history" : "Resume Library"}
      </a>
      <h1 className="text-3xl font-bold tracking-tight">
        {id ? "Upload new version" : "Upload resume"}
      </h1>
      <p className="text-muted">
        {id
          ? "Earlier versions and their corrections stay available."
          : "Every upload creates a separate resume, even if the filename matches."}
      </p>
      <Upload id={id} maxBytes={data.max_bytes} maxPages={data.max_pages} />
    </div>
  );
}
