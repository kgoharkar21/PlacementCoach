import { randomUUID } from "node:crypto";
import { expect, test, type Page } from "@playwright/test";

async function signIn(page: Page) {
  const email = randomUUID() + "@example.com",
    password = randomUUID();
  await page.goto("/register");
  await page.getByLabel("Full name").fill("Example Student");
  await page.getByLabel("Email", { exact: true }).fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByLabel("Confirm password").fill(password);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(
    page.getByText("Account created. Sign in to continue."),
  ).toBeVisible();
  await page.getByLabel("Email", { exact: true }).fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.getByText("Skip for now").click();
  await expect(page.getByText("Welcome, Example")).toBeVisible();
}
async function confirmResume(page: Page) {
  await expect(page.getByLabel("Resume PDF")).toBeEnabled();
  await page
    .getByLabel("Resume PDF")
    .setInputFiles(process.env.TEST_RESUME_PATH!);
  await page.getByRole("button", { name: "Upload PDF" }).click();
  await page
    .getByRole("button", { name: "Confirm details" })
    .click({ timeout: 15000 });
  await expect(page.getByText("Ready · Confirmed")).toBeVisible();
}

test("private tracker, review, grounded assistant and second student", async ({
  page,
  browser,
}, info) => {
  test.setTimeout(300000);
  page.setDefaultTimeout(20000);
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  const label = (name: string) => page.getByLabel(name, { exact: true });
  const checkPlaceholder = async (name: string) => {
    const colors = await label(name).evaluate((field) => {
      const hint = getComputedStyle(field, "::placeholder");
      return [hint.color, hint.opacity, getComputedStyle(field).backgroundColor];
    });
    // Muted text on a white field has a contrast ratio of 5.86 to 1.
    expect(colors).toEqual(["rgb(83, 102, 129)", "1", "rgb(255, 255, 255)"]);
  };
  for (const path of ["/applications", "/career-assistant"]) {
    await page.goto(path);
    await expect(page).toHaveURL(/login\?notice=required/);
  }
  await signIn(page);
  await page.getByRole("link", { name: "Application Tracker" }).click();
  await expect(page.getByText(/No applications yet/)).toBeVisible();
  await page.getByText("Add application").click();
  await expect(page).toHaveURL(/applications\/new$/);
  await expect(
    page.getByRole("heading", { name: "Add application" }),
  ).toBeVisible();
  await label("Company").fill("Northwind");
  await label("Role").fill("Data analyst");
  await label("Deadline").fill("2025-01-01");
  await button("Save application").click();
  await expect(page.getByText(/Overdue ·/)).toBeVisible();
  const path = new URL(page.url()).pathname;
  await button("Edit application").click();
  await page
    .getByRole("combobox", { name: "Status" })
    .selectOption("Interview");
  await label("Deadline").fill(
    new Date(Date.now() + 86400000).toISOString().slice(0, 10),
  );
  await button("+ Add round").click();
  await label("Round 1").fill("SQL exercise");
  await button("Save application").click();
  await expect(page.getByText("Status changed")).toBeVisible();
  await expect(page.getByText(/Interested → Interview/)).toBeVisible();
  await label("Milestone").fill("Reviewed portfolio");
  await button("Add event").click();
  await expect(page.getByText("Reviewed portfolio")).toBeVisible();
  await button("Review application").click();
  await expect(page.getByText(/Suggestion · high/)).toBeVisible();
  await button("Accept suggestion").click();
  await expect(page.getByText("Suggestion accepted")).toBeVisible();
  await expect(
    page.getByText(
      "Check remaining requirements and prepare the requested materials.",
      { exact: true },
    ),
  ).toBeVisible();
  await page.goto("/dashboard");
  const progress = page.getByRole("region", { name: "Application progress" });
  await expect(progress).toContainText("1 active");
  await expect(progress).toContainText("1 due within 7 days");
  await progress.getByRole("link", { name: /Open tracker/ }).click();
  await expect(
    page
      .getByRole("region", { name: "All applications" })
      .getByText("Interviews")
      .locator("..")
      .getByText("1"),
  ).toBeVisible();
  await checkPlaceholder("Search");
  await label("Search").fill("no matches");
  await button("Filter").click();
  await expect(page.getByText(/No matching applications/)).toBeVisible();
  await button("Clear").click();
  await page
    .getByRole("combobox", { name: "Status" })
    .selectOption("Interview");
  await page
    .getByRole("combobox", { name: "Deadline" })
    .selectOption("upcoming");
  await button("Filter").click();
  await expect(page.getByText("Northwind")).toBeVisible();
  await page.setViewportSize({ width: 375, height: 812 });
  await expect(page.getByText(/^Upcoming · \d{4}-/)).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(375);
  await page.screenshot({
    path: info.outputPath("tracker.png"),
    fullPage: true,
  });
  await page.goto("/resumes/upload");
  await confirmResume(page);
  await page.goto("/career-assistant");
  await expect(page.getByText("No conversations yet.")).toBeVisible();
  await button("New conversation").click();
  await expect(page).toHaveURL(/thread=/);
  const q = "Which programming languages and skills are on my resume?";
  await checkPlaceholder("Career question");
  await label("Career question").fill(q);
  const thread = new URL(page.url()).searchParams.get("thread");
  await page.route("**/messages", (r) => r.abort(), { times: 1 });
  await button("Send question").click();
  await expect(page.getByRole("main").getByRole("alert")).toBeVisible();
  await expect(
    page.getByRole("textbox", { name: "Career question" }),
  ).toHaveValue(q);
  await button("Send question").click();
  await expect(page.getByRole("status")).toContainText("Reply", {
    timeout: 10000,
  });
  await expect(page.getByRole("status")).toContainText(
    /Reply (completed|failed)/,
    {
      timeout: 190000,
    },
  );
  await expect(page.getByText("From your records")).toBeVisible();
  await expect(page.getByRole("log")).toContainText("Python");
  await expect(page.getByRole("log")).toContainText("SQL");
  await expect(page.getByRole("log")).toContainText("FastAPI");
  await page.locator("summary").first().click();
  await expect(page.getByText(/Source 1 · Reviewed resume/)).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(375);
  await page.screenshot({ path: info.outputPath("chat.png"), fullPage: true });
  await button("New conversation").click();
  await expect
    .poll(() => new URL(page.url()).searchParams.get("thread"))
    .not.toBe(thread);
  await expect(page.getByText(/Ask about your skills/)).toBeVisible();
  await page.getByRole("link", { name: q }).click();
  await expect(page.getByText("From your records")).toBeVisible();
  await page.reload();
  await expect(page.getByText("From your records")).toBeVisible();
  const b = await browser.newPage();
  await signIn(b);
  for (const target of [
    path,
    path + "/events",
    "/career-chat/conversations/" + thread,
  ]) {
    const status = await b.evaluate(
      async (path) => (await fetch("/api/v1" + path)).status,
      target,
    );
    expect(status).toBe(404);
  }
  await b.goto("/career-assistant");
  await b.getByRole("button", { name: "New conversation" }).click();
  await b.getByLabel("Career question").fill(q);
  await b.getByRole("button", { name: "Send question" }).click();
  await expect(b.getByText("More information needed")).toBeVisible({
    timeout: 30000,
  });
  await expect(b.getByRole("log")).not.toContainText("Python");
  await b.close();
  page.once("dialog", (d) => d.accept());
  await button("Delete conversation").click();
  await expect(
    page.getByRole("heading", { name: "What would you like to work on?" }),
  ).toBeVisible();
  await page.goto(path);
  page.once("dialog", (d) => d.accept());
  await button("Delete").click();
  await expect(page.getByText(/No applications yet/)).toBeVisible();
});
