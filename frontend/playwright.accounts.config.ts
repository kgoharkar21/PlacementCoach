import { defineConfig } from "@playwright/test";

if (process.env.API_INTERNAL_URL !== "http://127.0.0.1:8100") {
  throw new Error("Run python -m tests.browser from backend to provision isolated services.");
}

export default defineConfig({
  testDir: "./account-tests",
  testMatch: process.env.TEST_CAREER === "1" ? "career.spec.ts" : process.env.TEST_INTERVIEWS === "1" ? "interviews.spec.ts" : process.env.TEST_JOBS === "1" ? "jobs.spec.ts" : "accounts.spec.ts",
  outputDir: "test-results/accounts",
  workers: 1,
  use: {
    baseURL: "http://127.0.0.1:3100",
    channel: process.env.BROWSER_CHANNEL || undefined,
  },
  webServer: {
    command: "npm run start -- --port 3100",
    url: "http://127.0.0.1:3100/login",
    reuseExistingServer: false,
    timeout: 60000,
  },
});
