"use client";

import { useEffect, useState, type ReactNode } from "react";
import {
  ArrowUpRight,
  CircleAlert,
  CircleCheck,
  Clock3,
  Database,
  LoaderCircle,
  RefreshCw,
  Server,
  type LucideIcon,
} from "lucide-react";
import { fetchHealth, healthUrl, type Health } from "@/lib/api";

type Check = { health: Health | null; time: string };
type State = "Running" | "Connected" | "Unavailable" | "Unknown" | "Checking";

function Service({
  icon: Icon,
  name,
  detail,
  state,
}: {
  icon: LucideIcon;
  name: string;
  detail: string;
  state: State;
}) {
  const badge =
    state === "Unavailable"
      ? "bg-rose-50 text-rose-800"
      : state === "Unknown" || state === "Checking"
        ? "bg-slate-100 text-muted"
        : "bg-emerald-50 text-emerald-800";
  return (
    <li className="flex items-center gap-3 py-6 sm:gap-4">
      <span className="grid size-11 place-items-center rounded-xl bg-blue-50 text-brand sm:size-12">
        <Icon size={23} strokeWidth={1.8} />
      </span>
      <div>
        <h3 className="text-[15px] font-semibold tracking-tight sm:text-base">{name}</h3>
        <p className="mt-0.5 text-sm text-muted">{detail}</p>
      </div>
      <span
        className={`ml-auto inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-semibold sm:text-[13px] ${badge}`}
      >
        <span className="size-1.5 rounded-full bg-current" />
        {state}
      </span>
    </li>
  );
}

export function StatusPanel({ scene }: { scene: ReactNode }) {
  const [check, setCheck] = useState<Check | null>(null);
  const [request, setRequest] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    const timeout = window.setTimeout(() => controller.abort(), 8000);
    fetchHealth(controller.signal)
      .catch(() => null)
      .then((health) => {
        clearTimeout(timeout);
        if (active) setCheck({ health, time: new Date().toLocaleTimeString() });
      });
    return () => {
      active = false;
      clearTimeout(timeout);
      controller.abort();
    };
  }, [request]);

  const loading = check === null;
  const api = check?.health;
  const connected = api?.database === "connected";
  const summary = loading
    ? "Checking services…"
    : connected
      ? "All systems operational"
      : api
        ? "Database unavailable"
        : "Backend unavailable";
  const StatusIcon = loading ? LoaderCircle : connected ? CircleCheck : CircleAlert;

  return (
    <>
      <section className="relative isolate flex min-h-60 flex-col justify-center overflow-hidden rounded-3xl border border-[#d4e5fa] bg-[#eaf4ff] px-6 max-sm:justify-start max-sm:pt-7 sm:px-11">
        {scene}
        <h1 className="text-4xl font-bold tracking-[-.05em] lg:text-[48px] lg:leading-tight">
          System status
        </h1>
        <div
          role="status"
          className="mt-3 flex items-center gap-2 text-sm font-medium sm:text-base"
        >
          <StatusIcon
            size={21}
            className={
              loading ? "animate-spin text-brand" : connected ? "text-emerald-700" : "text-rose-700"
            }
          />
          {summary}
        </div>
      </section>
      <section
        aria-labelledby="services"
        className="mt-6 overflow-hidden rounded-3xl border border-line bg-white shadow-[0_4px_14px_#13264606] sm:mt-8"
      >
        <div className="px-5 sm:px-8">
          <div className="flex items-center justify-between gap-2 border-b border-line py-5 sm:py-6">
            <h2 id="services" className="text-lg font-semibold tracking-tight sm:text-xl">
              Service health
            </h2>
            <button
              disabled={loading}
              onClick={() => {
                setCheck(null);
                setRequest((n) => n + 1);
              }}
              className="flex cursor-pointer items-center gap-2 rounded-xl bg-brand px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-blue-700 disabled:cursor-wait disabled:bg-blue-600"
            >
              <RefreshCw size={16} className={loading ? "animate-spin" : ""} /> Refresh
            </button>
          </div>
          <ul className="divide-y divide-line">
            <Service
              icon={Server}
              name="Backend API"
              detail="FastAPI"
              state={loading ? "Checking" : api ? "Running" : "Unavailable"}
            />
            <Service
              icon={Database}
              name="Database"
              detail="PostgreSQL"
              state={
                loading ? "Checking" : !api ? "Unknown" : connected ? "Connected" : "Unavailable"
              }
            />
          </ul>
          {!loading && !connected && (
            <p role="alert" className="mb-5 rounded-xl bg-rose-50 p-4 text-sm text-rose-900">
              {!healthUrl
                ? "Set NEXT_PUBLIC_API_BASE_URL and restart Next.js."
                : api
                  ? "FastAPI is running, but it can’t reach PostgreSQL. Check the database service and connection settings, then refresh."
                  : "Couldn’t reach the health endpoint. Check that FastAPI is running and the API URL and CORS origins are correct, then refresh."}
            </p>
          )}
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line bg-[#fafbfd] px-5 py-4 text-[13px] font-medium text-muted sm:px-8 sm:py-5">
          <span className="flex items-center gap-2">
            <Clock3 size={15} />
            {loading ? "Checking now…" : "Last checked " + check.time}
          </span>
          {healthUrl && (
            <a
              href={healthUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center gap-1.5 rounded-sm text-brand hover:underline"
            >
              View health response <ArrowUpRight size={15} />
            </a>
          )}
        </div>
      </section>
    </>
  );
}
