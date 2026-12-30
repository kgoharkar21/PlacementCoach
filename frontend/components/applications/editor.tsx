"use client";
import { useState } from "react";
import {
  root,
  statuses,
  type Application,
  type Choice,
  type Page,
} from "@/lib/applications";
import { useResource, useWrite } from "./shared";

function Links({
  kind,
  current,
}: {
  kind: "jobs" | "versions";
  current?: string | null;
}) {
  const [page, setPage] = useState(1);
  const [value, setValue] = useState(current || "");
  const { data, notice } = useResource<Page<Choice>>(
    root + "/choices/" + kind + "?page=" + page,
  );
  const name = kind === "jobs" ? "job_id" : "version_id";
  return (
    <div>
      <label className="field-label">
        {kind === "jobs" ? "Saved job description" : "Tailored resume version"}
        <select
          className="field"
          name={name}
          value={value}
          onChange={(e) => setValue(e.target.value)}
        >
          <option value="">None</option>
          {value && !data?.items.some((x) => x.id === value) && (
            <option value={value}>Selected · {value.slice(0, 6)}</option>
          )}
          {data?.items.map((x) => (
            <option value={x.id} key={x.id}>
              {x.label}
            </option>
          ))}
        </select>
      </label>
      {notice}
      {page > 1 && (
        <button
          type="button"
          className="text-brand text-sm mr-3"
          onClick={() => setPage(page - 1)}
        >
          Previous options
        </button>
      )}
      {data?.more && (
        <button
          type="button"
          className="text-brand text-sm"
          onClick={() => setPage(page + 1)}
        >
          More options
        </button>
      )}
    </div>
  );
}
export function Editor({
  item,
  onClose,
}: {
  item?: Application;
  onClose?: (item?: Application) => void;
}) {
  const [rounds, setRounds] = useState(item?.rounds || []);
  const { busy, write, error } = useWrite();
  return (
    <form
      className="panel space-y-5"
      onSubmit={(e) => {
        e.preventDefault();
        const form = new FormData(e.currentTarget);
        const values = Object.fromEntries(form.entries());
        const payload = {
          ...values,
          rounds,
          applied_at: values.applied_at || null,
          deadline: values.deadline || null,
          next_date: values.next_date || null,
          version_id: values.version_id || null,
          job_id: values.job_id || null,
          revision: item?.revision,
        };
        void write<Application>(
          item ? root + "/" + item.id : root,
          payload,
          (saved) => {
            if (onClose) onClose(saved);
            else window.location.assign(root + "/" + saved.id);
          },
          item ? "PATCH" : "POST",
        );
      }}
    >
      <h1 className="text-2xl font-bold">
        {item ? "Edit application" : "Add application"}
      </h1>
      <fieldset disabled={busy} className="space-y-5">
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="field-label">
            Company
            <input
              className="field"
              name="company"
              required
              pattern=".*\S.*"
              maxLength={180}
              defaultValue={item?.company}
            />
          </label>
          <label className="field-label">
            Role
            <input
              className="field"
              name="role"
              required
              pattern=".*\S.*"
              maxLength={180}
              defaultValue={item?.role}
            />
          </label>
          <label className="field-label">
            Status
            <select className="field" name="status" defaultValue={item?.status}>
              {statuses.map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
          </label>
          <label className="field-label">
            Application date
            <input
              className="field"
              type="date"
              name="applied_at"
              defaultValue={item?.applied_at || ""}
            />
          </label>
          <label className="field-label">
            Deadline
            <input
              className="field"
              type="date"
              name="deadline"
              defaultValue={item?.deadline || ""}
            />
          </label>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <Links kind="jobs" current={item?.job_id} />
          <Links kind="versions" current={item?.version_id} />
        </div>
        <p className="text-xs text-muted">
          Optional links must refer to the same job. Linking a version keeps its
          download rules intact.
        </p>
        <fieldset className="space-y-3">
          <legend className="font-semibold text-sm">Interview rounds</legend>
          {rounds.map((r, i) => (
            <div key={i} className="flex flex-wrap gap-3 items-end">
              <label className="field-label flex-1 basis-48">
                Round {i + 1}
                <input
                  required
                  className="field"
                  maxLength={180}
                  value={r.name}
                  onChange={(e) =>
                    setRounds(
                      rounds.map((v, j) =>
                        i === j ? { ...v, name: e.target.value } : v,
                      ),
                    )
                  }
                />
              </label>
              <label className="field-label">
                Round date {i + 1}
                <input
                  type="date"
                  className="field"
                  value={r.scheduled || ""}
                  onChange={(e) =>
                    setRounds(
                      rounds.map((v, j) =>
                        i === j
                          ? { ...v, scheduled: e.target.value || null }
                          : v,
                      ),
                    )
                  }
                />
              </label>
              <button
                className="py-3 text-rose-800 text-sm"
                type="button"
                onClick={() => setRounds(rounds.filter((_, j) => j !== i))}
              >
                Remove round {i + 1}
              </button>
            </div>
          ))}
          <button
            type="button"
            disabled={rounds.length >= 20}
            className="text-sm font-semibold text-brand"
            onClick={() =>
              setRounds([...rounds, { name: "", scheduled: null }])
            }
          >
            + Add round
          </button>
        </fieldset>
        <label className="field-label">
          Notes
          <textarea
            className="field"
            name="notes"
            maxLength={4000}
            rows={4}
            defaultValue={item?.notes}
          />
        </label>
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="field-label">
            Next action
            <input
              className="field"
              name="next_action"
              maxLength={300}
              defaultValue={item?.next_action}
            />
          </label>
          <label className="field-label">
            Next action date
            <input
              className="field"
              type="date"
              name="next_date"
              defaultValue={item?.next_date || ""}
            />
          </label>
        </div>
        {error}
        <div className="flex gap-5 items-center">
          <button className="primary">
            {busy ? "Saving…" : "Save application"}
          </button>
          {onClose ? (
            <button type="button" onClick={() => onClose()}>
              Cancel
            </button>
          ) : (
            <a href={root}>Cancel</a>
          )}
        </div>
      </fieldset>
    </form>
  );
}
