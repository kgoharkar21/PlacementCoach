import { Brand } from "@/components/brand";
import { FlightScene } from "@/components/flight-scene";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <main className="mx-auto flex min-h-screen max-w-[530px] flex-col justify-center px-4 py-8">
      <div className="overflow-hidden rounded-3xl border border-line bg-white shadow-sm">
        <div className="relative isolate flex h-30 items-center bg-[#eaf4ff] pl-6 sm:pl-9">
          <div className="absolute inset-0 -z-10 overflow-hidden max-sm:left-[25%]">
            <FlightScene />
          </div>
          <Brand />
        </div>
        <div className="p-6 sm:p-9">{children}</div>
      </div>
    </main>
  );
}
