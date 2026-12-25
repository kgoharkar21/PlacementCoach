import { Workspace } from "@/components/jobs/workspace";
import { identifier } from "@/lib/resume-server";
import { pageNumber } from "@/lib/jobs";
export default async function JobPage({ params, searchParams }: PageProps<"/jobs/[jobId]">) {
  return (
    <Workspace id={identifier((await params).jobId)} page={pageNumber((await searchParams).page)} />
  );
}
