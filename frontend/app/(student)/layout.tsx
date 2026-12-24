import { Brand } from "@/components/brand";
import { StudentNav } from "@/components/student-nav";
export default function StudentLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <header className="border-b border-line bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-5 py-4 sm:px-10">
          <Brand />
          <StudentNav />
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-5 py-8 sm:px-10 sm:py-10">{children}</main>
    </>
  );
}
