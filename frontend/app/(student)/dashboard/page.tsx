import Link from "next/link";
import {
  FileText,
  BriefcaseBusiness,
  PenLine,
  ChartNoAxesColumn,
  Map,
  MessagesSquare,
  ClipboardList,
  MessageCircle,
  ArrowRight,
} from "lucide-react";
import { Completion } from "@/components/completion";
import { SessionExpiry } from "@/components/student-nav";
import { FlightScene } from "@/components/flight-scene";
import { callApi, requireProfile } from "@/lib/server-api";
import type {Totals} from "@/lib/applications";

export const metadata = { title: "Dashboard | CareerPilot AI" };

export default async function Dashboard() {
  const { profile, expiresAt } = await requireProfile();
  const response=await callApi("applications/summary").catch(()=>null);
  const stats:Totals|null=response?.ok ? await response.json():null;
  return (
    <div className="space-y-7">
      <SessionExpiry expiresAt={expiresAt} />
      <section className="relative isolate flex min-h-48 flex-col justify-center overflow-hidden rounded-3xl border border-blue-100 bg-[#eaf4ff] p-6 max-sm:justify-start max-sm:pb-32 sm:px-9">
        <FlightScene />
        <p className="mb-2 text-sm font-semibold text-brand">Dashboard</p>
        <h1 className="text-3xl font-bold tracking-tight wrap-anywhere sm:max-w-[54%] sm:text-4xl">
          Welcome, {profile.full_name.split(/\s+/)[0]}
        </h1>
      </section>
      <section className="panel flex flex-wrap items-center justify-between gap-6">
        <div className="min-w-0 flex-1 basis-56">
          <h2 className="text-lg font-semibold wrap-anywhere">{profile.full_name}</h2>
          <p className="mt-1 text-sm wrap-anywhere text-muted">{profile.email}</p>
          {profile.college && <p className="mt-1 text-sm wrap-anywhere">{profile.college}</p>}
          {profile.target_roles.length > 0 && (
            <p className="mt-1 text-sm wrap-anywhere">
              Target roles · {profile.target_roles.join(", ")}
            </p>
          )}
        </div>
        <Completion value={profile.completion} />
        <a href="/profile" className="primary">
          Edit profile <ArrowRight size={16} />
        </a>
      </section>
      <section aria-label="Application progress" className="flex flex-wrap items-center gap-3 text-sm">
        <h2 className="font-bold">Applications</h2>
        {stats ? <><span>{stats.active} active</span><span>{stats.upcoming} due within 7 days{stats.nearest && " · Next deadline "+stats.nearest}</span><span className="text-rose-800">{stats.overdue} overdue</span></>:<span>Summary unavailable</span>}
        <Link prefetch={false} href="/applications" className="font-semibold text-brand">Open tracker →</Link>
      </section>
      <section aria-labelledby="modules">
        <h2 id="modules" className="mb-4 text-xl font-bold tracking-tight">
          Career tools
        </h2>
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <li>
            <Link
              prefetch={false}
              href="/resumes"
              className="block h-full rounded-2xl border border-blue-200 bg-white p-5 text-brand hover:bg-blue-50"
            >
              <span className="mb-4 flex items-center justify-between">
                <FileText size={22} />
                <ArrowRight size={18} />
              </span>
              <h3 className="text-[15px] font-semibold">Resume Library</h3>
            </Link>
          </li>
          <li>
            <Link prefetch={false} href="/jobs" className="block h-full rounded-2xl border border-blue-200 bg-white p-5 text-brand hover:bg-blue-50">
              <span className="mb-4 flex items-center justify-between">
                <BriefcaseBusiness size={22} />
                <ArrowRight size={18} />
              </span>
              <h3 className="text-[15px] font-semibold">Job Matcher</h3>
            </Link>
          </li>
          {([["Skill Gap Analyzer", ChartNoAxesColumn, "/learning"], ["Learning Roadmap", Map, "/learning?tab=plans"], ["AI Resume Tailor", PenLine, "/resume-tailor"], ["Interview Coach", MessagesSquare, "/interviews"], ["Application Tracker", ClipboardList,"/applications"],["AI Career Assistant",MessageCircle,"/career-assistant"]] as const).map(([label, Icon, href]) => (
            <li key={label}>
              <Link prefetch={false} href={href} className="block h-full rounded-2xl border border-blue-200 bg-white p-5 text-brand hover:bg-blue-50">
                <span className="mb-4 flex items-center justify-between">
                  <Icon size={22} />
                  <ArrowRight size={18} />
                </span>
                <h3 className="text-[15px] font-semibold">{label}</h3>
              </Link>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
