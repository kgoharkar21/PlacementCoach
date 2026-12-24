import Link from "next/link";
import { SessionExpiry } from "@/components/student-nav";
import { Editor } from "@/components/resumes/editor";
import { identifier, readResume } from "@/lib/resume-server";
import { type Detail, versionPath } from "@/lib/resumes";
export default async function Details({
  params,
}: PageProps<"/resumes/[resumeId]/versions/[versionId]">) {
  const { resumeId, versionId } = await params;
  const { data, expiresAt } = await readResume<Detail>(
    "/" + identifier(resumeId) + "/versions/" + identifier(versionId),
  );
  const preview = "/api/v1" + versionPath(data) + "/preview";
  return (
    <div className="space-y-5">
      <SessionExpiry expiresAt={expiresAt} />
      <div className="flex flex-wrap gap-4 text-sm font-semibold text-brand">
        <Link prefetch={false} href="/resumes">
          ← Resume Library
        </Link>
        <a href={"/resumes/" + data.resume_id}>Version history</a>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="min-w-0">
          <h1 className="text-2xl font-bold wrap-anywhere">{data.filename}</h1>
          <p className="mt-1 text-sm text-muted">
            Version {data.number} · {data.extraction.page_count}{" "}
            {data.extraction.page_count === 1 ? "page" : "pages"}
          </p>
        </div>
        <a className="primary" href={"/resumes/upload?resumeId=" + data.resume_id}>
          Upload new version
        </a>
      </div>
      <div className="grid items-start gap-5 lg:grid-cols-2">
        <aside className="min-w-0 space-y-4 lg:sticky lg:top-4 lg:max-h-[95vh] lg:overflow-auto">
          <section className="panel">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-semibold">Original PDF</h2>
              <a
                href={preview}
                target="_blank"
                rel="noreferrer"
                className="text-sm font-semibold text-brand"
              >
                Open PDF ↗
              </a>
            </div>
            <iframe
              className="h-[48vh] w-full rounded-lg bg-slate-100 lg:h-[58vh]"
              src={preview}
              title="Original PDF"
            />
          </section>
          <details className="panel">
            <summary className="cursor-pointer font-semibold">Original extracted text</summary>
            {data.pages.map((p) => (
              <section key={p.page}>
                <h3 className="my-3 text-sm font-semibold text-brand">Page {p.page}</h3>
                <pre className="font-sans text-sm wrap-anywhere whitespace-pre-wrap">
                  {p.text || "No text found."}
                </pre>
              </section>
            ))}
          </details>
        </aside>
        <Editor detail={data} />
      </div>
    </div>
  );
}
