import { Brand } from "@/components/brand";
import { StudentNav } from "@/components/student-nav";
export default function StudentLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <a href="#workspace" className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-50 focus:bg-white focus:p-3">
        Skip to content
      </a>
      <header className="border-b border-line bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-5 py-4 sm:px-10">
          <Brand />
          <StudentNav />
        </div>
      </header>
      <main id="workspace" tabIndex={-1} className="mx-auto max-w-6xl px-5 py-8 sm:px-10 sm:py-10">{children}</main>
    </>
  );
}
