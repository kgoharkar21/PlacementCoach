"use client";

import { useState, useEffect, useRef } from "react";
import { usePathname } from "next/navigation";
import { LogOut } from "lucide-react";
import { errorMessage, submit } from "@/lib/student";

export function SessionExpiry({ expiresAt }: { expiresAt: number }) {
  useEffect(() => {
    let timer: number;
    function check() {
      const remaining = expiresAt - Date.now();
      if (remaining <= 0) window.location.replace("/login?notice=expired");
      else timer = window.setTimeout(check, Math.min(remaining, 2_000_000_000));
    }
    check();
    return () => clearTimeout(timer);
  }, [expiresAt]);
  return null;
}

export function StudentNav() {
  const events = useRef<BroadcastChannel | null>(null);
  const path = usePathname();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    const channel = new BroadcastChannel("careerpilot-account");
    events.current = channel;
    channel.onmessage = () => window.location.reload();
    function onShow(event: PageTransitionEvent) {
      if (event.persisted) window.location.reload();
    }
    window.addEventListener("pageshow", onShow);
    return () => {
      channel.close();
      window.removeEventListener("pageshow", onShow);
    };
  }, []);
  async function logout() {
    setBusy(true);
    setError("");
    try {
      await submit("auth/logout");
      events.current?.postMessage("logout");
      window.location.replace("/login?notice=logout");
    } catch (e) {
      setError(errorMessage(e));
      setBusy(false);
    }
  }
  return (
    <>
      <nav
        aria-label="Student"
        className="flex flex-wrap items-center gap-3 text-sm font-semibold max-sm:w-full sm:gap-5"
      >
        {["dashboard", "profile", "resumes", "jobs", "learning", "resume-tailor", "interviews","applications","career-assistant"].map((item) => (
          <a
            key={item}
            href={"/" + item}
            aria-current={path.split("/")[1] === item ? "page" : undefined}
            className="capitalize text-muted hover:text-brand aria-[current=page]:text-brand"
          >
            {item.replace("-", " ")}
          </a>
        ))}
        <button
          className="ml-auto flex cursor-pointer items-center gap-2 text-muted hover:text-brand"
          disabled={busy}
          onClick={logout}
        >
          <LogOut size={16} />
          {busy ? "Signing out…" : "Sign out"}
        </button>
      </nav>
      {error && (
        <p role="alert" className="error w-full">
          {error}
        </p>
      )}
    </>
  );
}
