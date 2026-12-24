"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { ArrowRight, Eye, EyeOff } from "lucide-react";
import { submit, errorMessage } from "@/lib/student";

function Password({
  confirm = false,
  register = false,
}: {
  confirm?: boolean;
  register?: boolean;
}) {
  const [visible, setVisible] = useState(false);
  const name = confirm ? "confirm_password" : "password";
  const label = confirm ? "Confirm password" : "Password";
  return (
    <div>
      <label htmlFor={name} className="field-label">
        {label}
      </label>
      <div className="relative">
        <input
          type={visible ? "text" : "password"}
          name={name}
          id={name}
          required
          autoComplete={register ? "new-password" : "current-password"}
          maxLength={128}
          className="field pr-12"
          aria-describedby={register && !confirm ? "length" : undefined}
        />
        <button
          type="button"
          aria-label={(visible ? "Hide " : "Show ") + (confirm ? "confirmation" : "password")}
          onClick={() => setVisible(!visible)}
          className="absolute inset-y-0 right-0 cursor-pointer px-3 text-muted"
        >
          {visible ? <EyeOff size={19} /> : <Eye size={19} />}
        </button>
      </div>
      {register && !confirm && (
        <p id="length" className="mt-1 text-xs text-muted">
          Use 12 to 128 characters.
        </p>
      )}
    </div>
  );
}

export function AuthForm({ register = false, message }: { register?: boolean; message?: string }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function handle(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const data = Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>;
    if (register) {
      if (!data.full_name.trim()) return setError("Enter your full name.");
      if (data.password.length < 12 || !data.password.trim())
        return setError("Enter a password with at least 12 characters.");
      if (data.password !== data.confirm_password) return setError("Passwords do not match.");
    }
    setError("");
    setBusy(true);
    try {
      const result = await submit(register ? "auth/register" : "auth/login", data);
      if (!register) {
        const channel = new BroadcastChannel("careerpilot-account");
        channel.postMessage("login");
        channel.close();
      }
      const destination = register
        ? "/login?notice=registered"
        : result.headers.has("x-first-login")
          ? "/profile?welcome=1"
          : "/dashboard";
      window.location.replace(destination);
    } catch (e) {
      setError(errorMessage(e));
      setBusy(false);
    }
  }
  return (
    <>
      <h1 className="text-3xl font-bold tracking-tight">
        {register ? "Create your account" : "Welcome back"}
      </h1>
      <p className="mt-2 text-sm text-muted">
        {register
          ? "Set up your CareerPilot AI student account."
          : "Sign in to your career workspace."}
      </p>
      {message && !error && (
        <p role="status" className="mt-4 rounded-xl bg-blue-50 p-3 text-sm text-blue-900">
          {message}
        </p>
      )}
      <form onSubmit={handle} method="post" className="mt-6 space-y-4" aria-busy={busy}>
        {register && (
          <label className="field-label">
            Full name
            <input
              className="field"
              name="full_name"
              autoComplete="name"
              maxLength={120}
              required
            />
          </label>
        )}
        <label className="field-label">
          Email
          <input
            className="field"
            name="email"
            type="email"
            autoComplete="email"
            maxLength={254}
            required
          />
        </label>
        <Password register={register} />
        {register && <Password register confirm />}
        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}
        <button className="primary mt-2 w-full" disabled={busy}>
          {busy
            ? register
              ? "Creating account…"
              : "Signing in…"
            : register
              ? "Create account"
              : "Sign in"}
          <ArrowRight size={17} />
        </button>
      </form>
      <p className="mt-6 text-center text-sm text-muted">
        {register ? "Already have an account? " : "New to CareerPilot AI? "}
        <Link
          href={register ? "/login" : "/register"}
          className="font-semibold text-brand hover:underline"
        >
          {register ? "Sign in" : "Create account"}
        </Link>
      </p>
    </>
  );
}
