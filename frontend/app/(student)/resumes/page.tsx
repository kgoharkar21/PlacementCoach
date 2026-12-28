import Link from "next/link";
import { FileUp, Files, Trash2 } from "lucide-react";
import { SessionExpiry } from "@/components/student-nav";
import { Trash } from "@/components/resumes/trash";
import { VersionInfo } from "@/components/resumes/version";
import { readResume } from "@/lib/resume-server";
import type { Library } from "@/lib/resumes";
export const metadata = { title: "Resume Library | CareerPilot AI" };
export default async function Resumes({ searchParams }: PageProps<"/resumes">) {
  const params = await searchParams;
  const trash = params.trash === "true";
  const page = Math.min(1000000, Math.max(1, Math.floor(Number(params.page)) || 1));
  const url = (n: number) => "?trash=" + trash + "&page=" + n;
  const { data, expiresAt } = await readResume<Library>(url(page));
  return (
    <div className="space-y-6">
      <SessionExpiry expiresAt={expiresAt} />
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">
            {trash ? "Private trash" : "Resume Library"}
          </h1>
          <p className="mt-2 text-sm text-muted">
            {trash
              ? "Restore a resume to open its files. Nothing is removed automatically."
              : "Review extracted details and keep previous versions of your PDFs."}
          </p>
        </div>
        {!trash && (
          <Link prefetch={false} href="/resumes/upload" className="primary">
            <FileUp size={18} />
            Upload resume
          </Link>
        )}
      </div>
      <div className="flex flex-wrap items-center justify-between gap-3 text-sm font-semibold">
        <span>
          {data.total} {data.total === 1 ? "resume" : "resumes"}
        </span>
        {!trash && (
          <Link prefetch={false} className="text-brand" href="/resume-tailor#versions">
            View tailored versions
          </Link>
        )}
        <a
          href={trash ? "/resumes" : "/resumes?trash=true"}
          className="flex items-center gap-2 text-brand"
        >
          {trash ? (
            <>
              <Files size={16} />
              Resume Library
            </>
          ) : (
            <>
              <Trash2 size={16} />
              Trash
            </>
          )}
        </a>
      </div>
      {!data.items.length && (
        <section className="panel text-center">
          <Files className="mx-auto my-4 text-brand" size={36} />
          <h2 className="mb-3 text-lg font-semibold">
            {page > 1 ? "No more resumes" : trash ? "Trash is empty" : "No resumes yet"}
          </h2>
          {!trash && page === 1 && (
            <p className="mb-4 text-sm text-muted">
              Upload a text-readable PDF to start reviewing your details.
            </p>
          )}
        </section>
      )}
      <ul className="space-y-4">
        {data.items.map(({ id, version_count, latest }) => (
          <li
            className="panel flex flex-col justify-between gap-5 sm:flex-row sm:items-center"
            key={id}
          >
            <VersionInfo row={latest} count={version_count} disabled={trash} />
            <div className="flex flex-wrap items-center gap-x-5 gap-y-2 text-sm font-semibold text-brand">
              {!trash && (
                <>
                  <a href={"/resumes/" + id}>Version history</a>
                  <a href={"/resumes/upload?resumeId=" + id}>New version</a>
                </>
              )}
              <Trash path={"/resumes/" + id} restore={trash} />
            </div>
          </li>
        ))}
      </ul>
      <nav
        aria-label="Resume pages"
        className="flex justify-between text-sm font-semibold text-brand"
      >
        {page > 1 && <a href={url(page - 1)}>Previous</a>}
        {page * data.page_size < data.total && (
          <a className="ml-auto" href={url(page + 1)}>
            Next
          </a>
        )}
      </nav>
    </div>
  );
}
