import Link from "next/link";
import { SessionExpiry } from "@/components/student-nav";
import { Trash } from "@/components/resumes/trash";
import { VersionInfo } from "@/components/resumes/version";
import { readResume, identifier } from "@/lib/resume-server";
import { type Version, versionPath } from "@/lib/resumes";
export default async function History({ params }: PageProps<"/resumes/[resumeId]">) {
  const id = identifier((await params).resumeId);
  const { data, expiresAt } = await readResume<Version[]>("/" + id + "/versions");
  const active = data.filter((row) => !row.deleted_at);
  return (
    <div className="space-y-5">
      <SessionExpiry expiresAt={expiresAt} />
      <Link prefetch={false} href="/resumes" className="text-sm font-semibold text-brand">
        ← Resume Library
      </Link>
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-3xl font-bold">Version history</h1>
        <a className="primary" href={"/resumes/upload?resumeId=" + id}>
          Upload new version
        </a>
      </div>
      <p className="text-sm text-muted">
        Version {active[0].number} is current. Restore deleted versions here. To remove the last
        version, move the resume to trash from your library.
      </p>
      {data.map((row) => (
        <section
          key={row.id}
          className="panel flex flex-col justify-between gap-4 sm:flex-row sm:items-center"
        >
          <VersionInfo row={row} disabled={!!row.deleted_at} />
          <div className="flex flex-wrap items-center gap-4 text-sm font-semibold text-brand">
            {!row.deleted_at && (
              <>
                <a href={versionPath(row)}>View details</a>
                <a
                  target="_blank"
                  rel="noreferrer"
                  href={"/api/v1" + versionPath(row) + "/preview"}
                >
                  Preview PDF ↗
                </a>
              </>
            )}
            {(row.deleted_at || active.length > 1) && (
              <Trash path={versionPath(row)} restore={!!row.deleted_at} />
            )}
          </div>
        </section>
      ))}
    </div>
  );
}
