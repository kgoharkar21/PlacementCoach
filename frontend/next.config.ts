import type { NextConfig } from "next";

// Only the optional, public development health origin may reach client code.
const publicOrigin = process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/+$/, "");
if (Object.keys(process.env).some(name =>
  name.startsWith("NEXT_PUBLIC_") && name !== "NEXT_PUBLIC_API_BASE_URL"
) || (publicOrigin && (!/^https?:\/\/[^/?#@]+$/.test(publicOrigin) ||
  new URL(publicOrigin).origin !== publicOrigin))) {
  throw new Error("Check the public API origin and remove other NEXT_PUBLIC_ settings.");
}

const config: NextConfig = {
  output: process.env.BUILD_STANDALONE === "1" ? "standalone" : undefined,
  poweredByHeader: false,
  async headers() {
    return [{
      source: "/:path*",
      headers: [
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "X-Frame-Options", value: "SAMEORIGIN" },
        { key: "Referrer-Policy", value: "no-referrer" },
      ],
    }];
  },
  devIndicators: false,
  agentRules: false,
  experimental: { agentUpgrade: false },
  turbopack: { root: process.cwd() },
};

export default config;
