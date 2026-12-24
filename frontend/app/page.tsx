import { ArrowUpRight, BookOpen } from "lucide-react";
import Link from "next/link";
import { Brand } from "@/components/brand";
import { docsUrl } from "@/lib/api";
import { StatusPanel } from "@/components/status-panel";
import { FlightScene } from "@/components/flight-scene";

export default function Home() {
  return (
    <>
      <header className="border-b border-line bg-white">
        <div className="mx-auto flex h-18 max-w-[1180px] items-center justify-between px-5 sm:px-10">
          <Brand />
          <div className="flex items-center gap-5 text-sm font-medium">
            {docsUrl && (
              <a
                href={docsUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="hidden items-center gap-2 rounded-sm hover:text-brand sm:flex"
              >
                <BookOpen size={17} /> API docs <ArrowUpRight size={15} />
              </a>
            )}
            <Link href="/login" className="primary">
              Sign in
            </Link>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-[1024px] px-4 py-7 sm:px-10 sm:py-14">
        <StatusPanel scene={<FlightScene />} />
      </main>
    </>
  );
}
