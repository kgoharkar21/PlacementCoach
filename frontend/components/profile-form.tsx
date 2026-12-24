"use client";

import { useState, type FormEvent } from "react";
import { Completion } from "@/components/completion";
import { submit, errorMessage, type StudentProfile } from "@/lib/student";

const sections = [
  [
    "Personal information",
    [
      ["full_name", "Full name"],
      ["email", "Email"],
      ["phone", "Phone (optional)"],
    ],
  ],
  [
    "Education",
    [
      ["college", "College or university"],
      ["degree", "Degree"],
      ["branch", "Branch or specialization"],
      ["graduation_year", "Graduation year"],
    ],
  ],
  [
    "Career preferences",
    [
      ["technical_skills", "Technical skills"],
      ["career_interests", "Career interests"],
      ["target_roles", "Target job roles"],
      ["preferred_locations", "Preferred job locations"],
    ],
  ],
] as const;

export function ProfileForm({ initial, welcome }: { initial: StudentProfile; welcome: boolean }) {
  const [profile, setProfile] = useState(initial);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = new FormData(event.currentTarget);
    const changes: Record<string, unknown> = {};
    setSaved(false);
    setError("");
    for (const [, fields] of sections) {
      for (const [key, label] of fields) {
        if (key === "email") continue;
        const original = profile[key];
        const raw = String(form.get(key) ?? "").trim();
        if (key === "full_name" && !raw) return setError("Enter your full name.");
        if (key === "phone" && raw && !/^\d{7,15}$/.test(raw.replace(/\D/g, "")))
          return setError("Enter a phone number with 7 to 15 digits.");
        let value: string | string[] | number | null = raw || null;
        if (Array.isArray(original)) {
          const list = raw
            .split(",")
            .map((v) => v.trim())
            .filter(Boolean);
          if (list.length > 40 || list.some((item) => item.length > 80))
            return setError(label + " allows up to 40 entries of 80 characters each.");
          value = list;
        } else if (key === "graduation_year" && raw) value = Number(raw);
        if (JSON.stringify(original) !== JSON.stringify(value)) changes[key] = value;
      }
    }
    if (!Object.keys(changes).length) return setError("No changes to save.");
    setBusy(true);
    try {
      const response = await submit("profile/me", changes);
      setProfile(await response.json());
      setSaved(true);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <div className="mb-6 flex flex-wrap items-center justify-between gap-5">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">
            {welcome ? "Set up your profile" : "My profile"}
          </h1>
          <p className="mt-2 text-sm text-muted">
            Add what you know now. You can update it anytime.
          </p>
        </div>
        <Completion value={profile.completion} />
      </div>
      {welcome && (
        <a
          href="/dashboard"
          className="mb-5 inline-block text-sm font-semibold text-brand hover:underline"
        >
          Skip for now and go to dashboard →
        </a>
      )}
      <form
        method="post"
        aria-busy={busy}
        onSubmit={save}
        onChange={() => {
          setSaved(false);
          setError("");
        }}
        className="space-y-5"
      >
        {sections.map(([heading, fields]) => (
          <fieldset disabled={busy} key={heading} aria-label={heading} className="panel">
            <h2 className="text-lg font-semibold">{heading}</h2>
            {heading === "Career preferences" && (
              <p className="mt-1 text-sm text-muted">Separate multiple entries with commas.</p>
            )}
            <div className="mt-5 grid gap-5 md:grid-cols-2">
              {fields.map(([key, label]) => {
                const value = profile[key];
                const year = key === "graduation_year";
                return (
                  <label key={key} className="field-label">
                    {label}
                    <input
                      name={key}
                      className="field"
                      required={key === "full_name"}
                      disabled={key === "email"}
                      type={
                        year
                          ? "number"
                          : key === "phone"
                            ? "tel"
                            : key === "email"
                              ? "email"
                              : "text"
                      }
                      autoComplete={key === "phone" ? "tel" : key === "full_name" ? "name" : "off"}
                      pattern={key === "phone" ? "[+0-9 \\(\\)\\-]+" : undefined}
                      min={year ? 1900 : undefined}
                      max={year ? 2100 : undefined}
                      maxLength={
                        key === "phone"
                          ? 25
                          : key === "college"
                            ? 180
                            : Array.isArray(value)
                              ? 3400
                              : 120
                      }
                      defaultValue={Array.isArray(value) ? value.join(", ") : (value ?? "")}
                    />
                  </label>
                );
              })}
            </div>
          </fieldset>
        ))}
        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}
        {saved && (
          <p role="status" className="text-sm font-semibold text-emerald-800">
            Your profile has been saved.
          </p>
        )}
        <div className="flex flex-wrap items-center gap-5 pb-6">
          <button className="primary" disabled={busy}>
            {busy ? "Saving…" : "Save changes"}
          </button>
          <a href="/dashboard" className="text-sm font-semibold text-brand hover:underline">
            Go to dashboard
          </a>
        </div>
      </form>
    </>
  );
}
