"use client";

import { useState } from "react";
import {
  change,
  contact,
  groups,
  lists,
  versionPath,
  type Detail,
  type Group,
  type Row,
} from "@/lib/resumes";
import { errorMessage } from "@/lib/student";
import { statuses } from "./version";

const groupNames = Object.keys(groups) as Group[];
const labels: Record<string, string> = {
  frameworks_tools: "Frameworks and tools",
  grade: "CGPA or percentage",
  branch: "Branch or specialization",
};
function label(key: string) {
  return labels[key] ?? key[0].toUpperCase() + key.slice(1).replaceAll("_", " ");
}
function Field({
  name,
  field,
  value,
  list = false,
}: {
  name: string;
  field: string;
  value: string | null;
  list?: boolean;
}) {
  const long = [
    "summary",
    "description",
    "responsibilities",
    "contributions",
    "achievements",
  ].includes(field);
  return (
    <div className="min-w-0">
      <label htmlFor={name} className="field-label">
        {label(field)}
      </label>
      {list || long ? (
        <textarea
          className="field"
          rows={list ? 2 : 3}
          id={name}
          name={name}
          defaultValue={value ?? ""}
          maxLength={list ? undefined : 12000}
        />
      ) : (
        <input
          className="field"
          type={field === "email" ? "email" : "text"}
          id={name}
          name={name}
          defaultValue={value ?? ""}
          maxLength={300}
        />
      )}
    </div>
  );
}

function Records({
  group,
  original,
  onEdit,
}: {
  group: Group;
  original: Row[];
  onEdit: () => void;
}) {
  const [rows, setRows] = useState(() => original.map((row, i) => ({ row, key: String(i) })));
  return (
    <section className="panel space-y-4">
      <h3 className="text-lg font-semibold">{label(group)}</h3>
      {rows.map(({ row, key }, index) => (
        <fieldset key={key} className="min-w-0 space-y-3 border-t border-line pt-3">
          <input type="hidden" name={group} value={key} />
          <div className="flex items-center justify-between text-sm font-semibold">
            <span>Entry {index + 1}</span>
            <button
              type="button"
              className="cursor-pointer text-rose-700"
              onClick={() => {
                onEdit();
                setRows(rows.filter((r) => r.key !== key));
              }}
            >
              Remove entry
            </button>
          </div>
          {groups[group].map((field) => (
            <Field
              key={field}
              field={field}
              name={[group, key, field].join(".")}
              value={row[field] ?? null}
            />
          ))}
        </fieldset>
      ))}
      <button
        type="button"
        className="cursor-pointer text-sm font-semibold text-brand"
        onClick={() => {
          onEdit();
          setRows([...rows, { row: {}, key: crypto.randomUUID() }]);
        }}
      >
        + Add{" "}
        {group === "projects"
          ? "project"
          : group === "certifications"
            ? "certification"
            : group + " entry"}
      </button>
    </section>
  );
}

// Use the current form values at submit time so typing doesn't rerender the editor.
function collect(form: FormData) {
  const data: Record<string, string | string[] | Row[] | null> = {};
  const value = (key: string) => String(form.get(key) ?? "").trim() || null;
  for (const key of contact) data[key] = value(key);
  for (const key of lists)
    data[key] = (value(key) ?? "")
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean);
  for (const group of groupNames) {
    data[group] = form
      .getAll(group)
      .map((key) =>
        Object.fromEntries(
          groups[group].map((field) => [field, value([group, key, field].join("."))]),
        ),
      );
  }
  return data;
}
function Suggestions({ detail }: { detail: Detail }) {
  const entries: { key: string; text: string }[] = [];
  function visit(value: unknown, key: string) {
    if (typeof value === "string") entries.push({ key, text: value });
    else if (value && typeof value === "object")
      for (const [field, child] of Object.entries(value))
        visit(child, key ? key + "." + field : field);
  }
  visit(detail.parsed, "");
  return (
    <details className="panel">
      <summary className="cursor-pointer font-semibold">
        Automatic extraction · {entries.length} fields
      </summary>
      {!entries.length && <p className="mt-3 text-sm">No fields detected.</p>}
      <dl className="mt-3 text-sm wrap-anywhere">
        {entries.map(({ key, text }) => {
          const pages = detail.extraction.evidence[key];
          return (
            <div className="border-t border-line py-2" key={key}>
              <dt className="font-semibold text-muted">
                {key
                  .split(".")
                  .map((k) => (/^\d+$/.test(k) ? Number(k) + 1 : label(k)))
                  .join(" · ")}
                {pages && " — p. " + pages.join(", ")}
              </dt>
              <dd className="mt-1 whitespace-pre-wrap">{text}</dd>
            </div>
          );
        })}
      </dl>
    </details>
  );
}
export function Editor({ detail }: { detail: Detail }) {
  const [current, setCurrent] = useState(detail);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [manual, setManual] = useState(false);
  const [changed, setChanged] = useState(false);
  const initial = detail.corrections ?? detail.parsed;
  const path = versionPath(detail);
  async function save(payload?: object) {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const response = payload
        ? await change(path + "/extracted-data", "PUT", payload)
        : await change(path + "/retry", "POST");
      if (!payload) {
        window.location.reload();
        return;
      }
      const result: Detail = await response.json();
      setCurrent(result);
      setChanged(false);
      setMessage(result.confirmed_at ? "Details confirmed." : "Draft saved.");
    } catch (e) {
      setError(errorMessage(e));
    }
    setBusy(false);
  }
  const failed = current.status === "failed" && !manual;
  return (
    <div className="min-w-0 space-y-4">
      <section className="panel space-y-3">
        <h2 className="text-xl font-bold">Review extracted details</h2>
        <p className="text-sm font-semibold text-brand" role="status">
          {statuses[current.status]} ·{" "}
          {current.confirmed_at
            ? "Confirmed"
            : current.corrected_at
              ? "Corrected draft"
              : "Automatic extraction"}
        </p>
        {current.extraction.insufficient_text && (
          <p className="rounded-xl bg-amber-50 p-3 text-sm text-amber-950">
            Too little text to verify. This PDF may be scanned or image-based. Upload a new version
            with selectable text. This version will stay in review.
          </p>
        )}
        {failed ? (
          <>
            <p className="text-sm">
              We couldn’t identify the fields. Your PDF and page text are saved.
            </p>
            <button className="primary" disabled={busy} onClick={() => save()}>
              Retry extraction
            </button>
            <button
              className="ml-3 cursor-pointer text-sm font-semibold text-brand"
              disabled={busy}
              onClick={() => {
                setError("");
                setManual(true);
              }}
            >
              Enter manually
            </button>
            {error && (
              <p className="error" role="alert">
                {error}
              </p>
            )}
          </>
        ) : (
          <p className="text-sm text-muted">
            Check every field against your PDF. Add only verified details. Saving a draft clears
            confirmation and leaves the source unchanged.
          </p>
        )}
      </section>
      <Suggestions detail={detail} />
      {!failed && (
        <form
          method="post"
          autoComplete="off"
          onChange={() => {
            setChanged(true);
            setMessage("");
          }}
          onSubmit={(e) => {
            e.preventDefault();
            const confirm =
              (e.nativeEvent as SubmitEvent).submitter?.getAttribute("value") === "confirm";
            const data = collect(new FormData(e.currentTarget));
            void save({ data, confirm });
          }}
        >
          <fieldset disabled={busy} className="min-w-0 space-y-4">
            <section className="panel space-y-4">
              <h3 className="text-lg font-semibold">Personal information</h3>
              {contact.map((key) => (
                <Field key={key} field={key} name={key} value={initial[key]} />
              ))}
            </section>
            <section className="panel space-y-4">
              <h3 className="text-lg font-semibold">Links, skills and achievements</h3>
              <p className="text-sm text-muted">Enter one item per line.</p>
              {lists.map((key) => (
                <Field key={key} field={key} name={key} list value={initial[key].join("\n")} />
              ))}
            </section>
            {groupNames.map((group) => (
              <Records
                onEdit={() => setChanged(true)}
                key={group}
                group={group}
                original={initial[group]}
              />
            ))}
            <div className="sticky bottom-0 space-y-2 rounded-xl border border-line bg-white p-3 shadow-sm">
              {error && (
                <p className="error" role="alert">
                  {error}
                </p>
              )}
              <p role="status" className="text-sm font-semibold text-brand">
                {busy ? "Saving…" : changed ? "Unsaved changes" : message}
              </p>
              <div className="flex flex-wrap items-center gap-4">
                <button
                  type="submit"
                  value="draft"
                  className="cursor-pointer px-1 text-sm font-semibold text-brand"
                >
                  Save draft
                </button>
                <button type="submit" className="primary" value="confirm">
                  Confirm details
                </button>
              </div>
            </div>
          </fieldset>
        </form>
      )}
    </div>
  );
}
