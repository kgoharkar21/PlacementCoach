import { expect, test } from "@playwright/test";

test("renders the live API and database response", async ({ page }, testInfo) => {
  const live = page.waitForResponse((response) => response.url().endsWith("/api/v1/health"));
  await page.goto("/");
  const response = await live;
  expect(response.ok()).toBeTruthy();
  expect(await response.json()).toEqual({ backend: "running", database: "connected" });
  await expect(page.getByText("All systems operational")).toBeVisible();
  await expect(page.getByText("Running", { exact: true })).toBeVisible();
  await expect(page.getByText("Connected", { exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "View health response" })).toHaveAttribute(
    "href",
    response.url(),
  );
  await page.screenshot({ path: testInfo.outputPath("desktop.png"), fullPage: true });
});

test("shows loading, handles a network outage and retries against the real API", async ({
  page,
}) => {
  // Interrupt the network request without providing any substitute API response.
  let release!: () => void;
  const wait = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route("**/api/v1/health", async (route) => {
    await wait;
    await route.abort("connectionrefused");
  });
  await page.goto("/");
  await expect(page.getByText("Checking services…")).toBeVisible();
  release();
  await expect(page.getByRole("main").getByRole("alert")).toContainText("Couldn’t reach");
  await expect(page.getByText("Unknown", { exact: true })).toBeVisible();
  await page.unroute("**/api/v1/health");
  await page.getByRole("button", { name: "Refresh" }).click();
  await expect(page.getByText("All systems operational")).toBeVisible();
});

test("mobile status view fits the screen", async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/");
  await expect(page.getByText("All systems operational")).toBeVisible();
  await expect(page.getByRole("button", { name: "Refresh" })).toBeInViewport();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  await page.screenshot({ path: testInfo.outputPath("mobile.png"), fullPage: true });
});
