import { callApi } from "@/lib/server-api";

const id = "[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}";
const parent = "resumes/" + id;
const version = parent + "/versions/" + id;
const item = "(?:" + parent + "|" + version + ")";
const interview = "interviews/" + id;
const job = "jobs/" + id;
const match = job + "/matches/" + id;
const plan = "learning/plans/" + id;
const tailor = "resume-tailors/" + id;
const report = "learning/reports/" + id;
const tracker = "applications/" + id;
const chat = "career-chat/conversations";
const thread = chat + "/" + id;
const allowed: Record<string, RegExp> = {
  PATCH: new RegExp("^" + tracker + "$"),
  GET: new RegExp(
    "^(?:health|applications|applications/choices/(?:jobs|versions)|" + tracker + "(?:/events)?|" + chat + "|" + thread + "|agent-runs/" + id + "|" + interview + "/status|" + tailor + "/(?:status|quiz|attempts(?:/" + id + ")?|download/(?:pdf|docx))|" + plan + "/status|resumes|" + version + "/preview|" + parent + "/versions|" + match + "/status)$",
  ),
  PUT: new RegExp("^(?:" + plan + "/tasks/" + id + "|profile/me|" + version + "/extracted-data|" + job + ")$"),
  DELETE: new RegExp("^(?:" + item + "|" + job + "|" + tracker + "|" + thread + ")$"),
  POST: new RegExp(
    "^(?:applications|" + tracker + "/(?:events|review|accept)|" + chat + "|" + thread + "/messages|interviews|" + interview + "/(?:answers|transition|practice/" + id + ")|resume-tailors|" + tailor + "/attempts|learning/(?:plans|materials)|" + plan + "/(?:approve|tasks)|" +
      report + "/(?:confirm|priorities)|jobs|jobs/pdf|" +
      job +
      "/(?:analyze|restore)|" +
      match +
      "/confirm-missing|auth/(?:register|login|logout)|resumes|" +
      parent +
      "/versions|" +
      item +
      "/restore|" +
      version +
      "/retry)$",
  ),
};

// Forward only known actions and authorized file requests. Keep multipart boundaries intact.
async function forward(request: Request, context: RouteContext<"/api/v1/[...path]">) {
  const path = (await context.params).path.join("/");
  if (!allowed[request.method]?.test(path)) return new Response(null, { status: 404 });
  const upload =
    request.method === "POST" &&
    (path === "resumes" || path === "jobs/pdf" || path.endsWith("/versions"));
  const page = new URL(request.url).searchParams.get("page");
  const workspace = path.startsWith("applications") || path.startsWith(chat);
  const suffix = workspace ? new URL(request.url).search :
    (path === "resumes" || path.endsWith("/attempts")) && request.method === "GET" && page && /^\d{1,6}$/.test(page)
      ? "?page=" + page
      : "";
  const json =
    request.method === "PATCH" || (workspace && request.method === "POST") ||
    request.method === "PUT" ||
    path.startsWith("auth/") ||
    (request.method === "POST" && (path.startsWith("interviews") || path.startsWith("resume-tailors") || path.startsWith("jobs") || path.startsWith("learning/")) && !upload);
  const type = request.headers.get("content-type") || "";
  if (
    (json && !type.startsWith("application/json")) ||
    (upload && !type.startsWith("multipart/form-data;"))
  ) {
    return new Response(null, { status: 415 });
  }
  try {
    const incoming = new Headers({
      origin: request.headers.get("origin") || "",
      "x-careerpilot": request.headers.get("x-careerpilot") || "",
    });
    if (json || upload) incoming.set("content-type", type);
    if (json && Number(request.headers.get("content-length")) > 2 * 1024 * 1024)
      return Response.json({ message: "Request is too large." }, { status: 413 });
    if (upload) {
      const length = request.headers.get("content-length");
      if (!length)
        return Response.json({ message: "Upload a file with a known size." }, { status: 411 });
      incoming.set("content-length", length);
    }
    const response = await callApi(path + suffix, {
      method: request.method,
      body: upload || json ? request.body : undefined,
      duplex: "half",
      headers: incoming,
    } as RequestInit);
    const headers = new Headers({ "cache-control": "private, no-store" });
    for (const key of [
      "content-type",
      "set-cookie",
      "x-first-login",
      "x-request-id",
      "retry-after",
      "content-disposition",
      "x-content-type-options",
      "cross-origin-resource-policy",
      "x-frame-options",
    ]) {
      const value = response.headers.get(key);
      if (value) headers.set(key, value);
    }
    return new Response(response.body, { status: response.status, headers });
  } catch {
    return Response.json(
      { message: "Unable to reach the service. Please try again." },
      { status: 503 },
    );
  }
}

export { forward as PUT, forward as POST, forward as GET, forward as DELETE, forward as PATCH };
