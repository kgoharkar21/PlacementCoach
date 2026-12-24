import { callApi } from "@/lib/server-api";

// Only forward the four browser mutations. Never forward arbitrary headers or URLs.
async function forward(request: Request, context: RouteContext<"/api/v1/[...path]">) {
  const path = (await context.params).path.join("/");
  const paths =
    request.method === "PUT" ? ["profile/me"] : ["auth/register", "auth/login", "auth/logout"];
  if (!paths.includes(path)) return new Response(null, { status: 404 });
  if (!request.headers.get("content-type")?.startsWith("application/json")) {
    return new Response(null, { status: 415 });
  }
  try {
    const response = await callApi(path, {
      method: request.method,
      body: await request.text(),
      headers: {
        "content-type": "application/json",
        origin: request.headers.get("origin") || "",
        "x-careerpilot": request.headers.get("x-careerpilot") || "",
      },
    });
    const headers = new Headers({ "cache-control": "private, no-store" });
    for (const key of ["content-type", "set-cookie", "x-first-login"]) {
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

export { forward as PUT, forward as POST };
