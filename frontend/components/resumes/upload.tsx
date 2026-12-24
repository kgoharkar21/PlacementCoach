"use client";
import { useState, useSyncExternalStore } from "react";
import { FileUp } from "lucide-react";
import { versionPath } from "@/lib/resumes";

const subscribe = () => () => {};

export function Upload({
  id,
  maxBytes,
  maxPages,
}: {
  id?: string;
  maxBytes: number;
  maxPages: number;
}) {
  // Wait for hydration before accepting a file selection.
  const interactive = useSyncExternalStore(
    subscribe,
    () => true,
    () => false,
  );
  const [file, setFile] = useState<File>();
  const [progress, setProgress] = useState<number | null>(null);
  const [error, setError] = useState("");
  const busy = progress !== null;
  function select(file?: File) {
    if (busy) return;
    const error = !file
      ? ""
      : !file.name.toLowerCase().endsWith(".pdf") || file.type !== "application/pdf"
        ? "Choose a PDF file."
        : file.size > maxBytes
          ? "This PDF exceeds the size limit."
          : !file.size
            ? "The file is empty."
            : "";
    setError(error);
    setFile(error ? undefined : file);
  }
  function upload() {
    if (!file || busy) return;
    const body = new FormData();
    body.append("file", file);
    const request = new XMLHttpRequest();
    request.open("POST", "/api/v1/resumes" + (id ? "/" + id + "/versions" : ""));
    request.setRequestHeader("X-CareerPilot", "1");
    request.responseType = "json";
    request.timeout = 95000;
    request.upload.onprogress = (e) => {
      if (e.lengthComputable) setProgress(Math.floor((100 * e.loaded) / e.total));
    };
    request.upload.onload = () => setProgress(100);
    request.onload = () => {
      if (request.status === 201 && request.response?.id)
        window.location.replace(versionPath(request.response));
      else if (request.status === 401) window.location.replace("/login?notice=expired");
      else {
        setProgress(null);
        setError(request.response?.message || "Unable to process this file. Try another PDF.");
      }
    };
    request.onerror = request.ontimeout = () => {
      setProgress(null);
      setError("Connection interrupted. Check your library before uploading again.");
    };
    setProgress(0);
    setError("");
    request.send(body);
  }
  return (
    <section className="panel space-y-5">
      <label
        className="flex cursor-pointer flex-col items-center gap-3 rounded-xl border-2 border-dashed border-blue-200 bg-blue-50/40 p-6 text-center text-sm focus-within:ring-2 focus-within:ring-brand"
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          select(e.dataTransfer.files[0]);
        }}
      >
        <FileUp className="text-brand" size={36} />
        <span className="font-semibold">Choose a PDF or drop it here</span>
        <span className="text-muted">
          Up to {Number((maxBytes / 1048576).toFixed(3))} MiB · {maxPages} pages · No password
          protection
        </span>
        <input
          className="sr-only"
          type="file"
          aria-label="Resume PDF"
          accept=".pdf,application/pdf"
          disabled={!interactive || busy}
          onChange={(e) => {
            select(e.target.files?.[0]);
            e.target.value = "";
          }}
        />
        {file && (
          <span className="max-w-full font-semibold wrap-anywhere text-brand">{file.name}</span>
        )}
      </label>
      <p className="text-sm text-muted">
        Use a PDF with selectable text. You’ll review the extracted information before confirming
        it.
      </p>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {progress !== null && (
        <div role="status" className="text-sm text-brand">
          <progress
            aria-label="Upload progress"
            className="block w-full"
            max={100}
            value={progress}
          />
          {progress === 100 ? "Processing PDF…" : "Uploading PDF… " + progress + "%"}
        </div>
      )}
      <button className="primary" onClick={upload} disabled={!file || busy}>
        {busy ? "Please wait…" : "Upload PDF"}
      </button>
    </section>
  );
}
