import { ArrowUpRight, BookOpen, Terminal } from "lucide-react";
import { docsUrl } from "@/lib/api";
import { StatusPanel } from "@/components/status-panel";
import { FlightScene } from "@/components/flight-scene";

export default function Home() {
  return (
    <>
      <header className="border-b border-line bg-white">
        <div className="mx-auto flex h-18 max-w-[1180px] items-center justify-between px-5 sm:px-10">
          <div className="flex items-center gap-2.5 text-xl font-bold tracking-[-.045em]">
            <svg width="38" height="38" viewBox="0 0 40 40" aria-hidden="true">
              <rect width="40" height="40" rx="12" fill="#245ced" />
              <path d="m7 18 26-10-10 25-5-10 9-10-12 8z" fill="white" />
              <path d="m15 21 12-8-9 10-2 5z" fill="#afceff" />
            </svg>
            <span>
              CareerPilot <span className="text-brand">AI</span>
            </span>
          </div>
          <div className="flex items-center gap-5 text-sm font-medium">
            <span className="hidden items-center gap-2 border-r border-line pr-5 text-muted sm:flex">
              <Terminal size={17} /> Development
            </span>
            {docsUrl && (
              <a
                href={docsUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-2 rounded-sm hover:text-brand"
              >
                <BookOpen size={17} /> API docs <ArrowUpRight size={15} />
              </a>
            )}
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-[1024px] px-4 py-7 sm:px-10 sm:py-14">
        <StatusPanel scene={<FlightScene />} />
      </main>
    </>
  );
}
