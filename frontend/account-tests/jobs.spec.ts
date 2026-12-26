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
  await expect(page.getByText("Account created. Sign in to continue.")).toBeVisible();
  await page.getByLabel("Email", { exact: true }).fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.getByText("Skip for now").click();
  await expect(page.getByText("Welcome, Example")).toBeVisible();
}
async function confirmResume(page: Page) {
  await expect(page.getByLabel("Resume PDF")).toBeEnabled();
  await page.getByLabel("Resume PDF").setInputFiles(process.env.TEST_RESUME_PATH!);
  await page.getByRole("button", { name: "Upload PDF" }).click();
  await page.getByRole("button", { name: "Confirm details" }).click({ timeout: 15000 });
  await expect(page.getByText("Ready · Confirmed")).toBeVisible();
}
async function selectVersion(page: Page, number: number) {
  await page.getByLabel("Source resume").selectOption({ index: 1 });
  await page
    .getByLabel("Exact version")
    .selectOption({ label: "Version " + number + " · sample.pdf" });
}
test("anonymous jobs and invalid inputs", async ({ page }) => {
  for (const path of ["/jobs", "/jobs/new", "/jobs/" + randomUUID()]) {
    await page.goto(path);
    await expect(page).toHaveURL(/login\?notice=required/);
  }
  await signIn(page);
  await page.goto("/jobs/new");
  await page.getByRole("textbox", { name: "Job description", exact: true }).fill("  ");
  await page.getByRole("button", { name: "Save job" }).click();
  await expect(page.getByRole("main").getByRole("alert")).toContainText("Enter a job description");
  await page.getByRole("textbox", { name: "Job description", exact: true }).fill("Required: SQL");
  await page.getByRole("button", { name: "Save and analyze" }).click();
  await expect(page.getByRole("main").getByRole("alert")).toContainText("Select a resume");
  page.once("dialog", (dialog) => dialog.accept());
  await page
    .getByLabel("Import JD PDF")
    .setInputFiles({ name: "jd.pdf", mimeType: "application/pdf", buffer: Buffer.from("invalid") });
  await expect(page.getByRole("main").getByRole("alert")).toContainText("damaged or unreadable");
});
test("real local analysis, evidence, clarification, version history and mobile retry", async ({
  page,
}, info) => {
  test.setTimeout(160000);
  page.setDefaultTimeout(12000);
  await signIn(page);
  await page.goto("/resumes/upload");
  await confirmResume(page);
  await page.getByRole("link", { name: "Upload new version" }).click();
  await confirmResume(page);
  await page.goto("/dashboard");
  await page.getByRole("link", { name: "Job Matcher" }).click();
  await expect(page.getByText("No saved jobs yet")).toBeVisible();
  await page.getByRole("link", { name: "Add job description" }).click();
  await page.getByLabel("Company").fill("Example");
  await page.getByLabel("Job title").fill("Data Engineer");
  await page
    .getByRole("textbox", { name: "Job description", exact: true })
    .fill(
      "Required skills: Python, SQL and Docker\nPreferred skills: Rust\nResponsibilities: Write tests",
    );
  await selectVersion(page, 1);
  await page.getByRole("button", { name: "Save and analyze" }).click();
  await expect(
    page.getByRole("status").filter({ hasText: /Analyzing|Queued|Retrieving/ }),
  ).toBeVisible({ timeout: 15000 });
  await expect(page.getByRole("heading", { name: "Matched", exact: true })).toBeVisible({
    timeout: 85000,
  });
  const original = page.url();
  await expect(page.locator("#partial")).toContainText("SQL and Docker");
  await expect(page.locator("#unverified")).toContainText("Rust");
  await page.locator("#matched summary").first().click();
  await expect(page.locator("#matched")).toContainText("Page 1");
  await expect(page.getByText(/Original PDF · sample.pdf · Version 1/).first()).toBeVisible();
  await page.screenshot({ path: info.outputPath("report.png"), fullPage: true });
  page.on("dialog", (dialog) => dialog.accept());
  await page.locator("#unverified button").first().click();
  await expect(page.locator("#missing")).toContainText("Rust");
  await page.goto("/jobs");
  await page.getByText("View and analyze").click();
  await page.locator("#history a").nth(1).click();
  await expect(page).toHaveURL(original);
  await page.getByText("Job and analysis history").click();
  await page
    .getByRole("textbox", { name: "Job description", exact: true })
    .fill("Summary: Unclear role");
  await selectVersion(page, 2);
  await page.getByRole("button", { name: "Save and analyze" }).click();
  await expect(page.getByRole("main").getByRole("alert")).toContainText(
    "verify every requirement",
    {
      timeout: 70000,
    },
  );
  await page.getByText("Review inputs and retry").click();
  await page.setViewportSize({ width: 375, height: 812 });
  await page
    .getByRole("textbox", { name: "Job description", exact: true })
    .fill("Required skills: Git");
  await selectVersion(page, 2);
  await page.getByRole("button", { name: "Save and analyze" }).click();
  await expect(page.locator("#matched")).toContainText("Git", { timeout: 70000 });
  await expect(page.getByText(/JD revision 3 · sample.pdf · Version 2/)).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  await page.screenshot({ path: info.outputPath("mobile.png"), fullPage: true });
  await page.goto(original);
  await expect(page.locator("#unverified")).toContainText("Rust");
});

test("anonymous learning routes and private API", async ({ page }) => {
  for (const path of [
    "/learning",
    "/learning/reports/" + randomUUID(),
    "/learning/plans/" + randomUUID(),
  ]) {
    await page.goto(path);
    await expect(page).toHaveURL(/login\?notice=required/);
  }
  const result = await page.request.get("/api/v1/learning/plans/" + randomUUID() + "/status");
  expect(result.status()).toBe(401);
});

test("saved match to a reviewed roadmap and persistent weekly progress", async ({ page }, info) => {
  test.setTimeout(210000);
  page.setDefaultTimeout(15000);
  const button = (name: string) => page.getByRole("button", { name, exact: true });
  await signIn(page);
  await page.getByRole("link", { name: "Skill Gap Analyzer" }).click();
  await expect(page.getByText("No completed job matches yet.")).toBeVisible();
  await page.goto("/resumes/upload");
  await confirmResume(page);
  await page.goto("/jobs/new");
  await page.getByLabel("Job title").fill("Data Engineer");
  await page
    .getByRole("textbox", { name: "Job description", exact: true })
    .fill("Required skills: Python, SQL and Docker\nPreferred skills: Rust");
  await selectVersion(page, 1);
  await button("Save and analyze").click();
  await page.getByRole("link", { name: "Review skill gaps" }).click({ timeout: 85000 });
  await expect(page.getByText("Partially matched", { exact: true })).toBeVisible();
  await expect(page.getByText("Matched", { exact: true })).toBeVisible();
  await expect(page.getByText("Unverified", { exact: true })).toBeVisible();
  await button("No, I need to learn it").click();
  await expect(page.getByText(/Confirmed missing · student clarification/)).toBeVisible();
  await page.reload();
  await expect(button("No, I need to learn it")).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByLabel("Target role or learning goal")).toHaveValue("Data Engineer");
  const today = await page.getByLabel("Start date").inputValue();
  await page.getByLabel("Target date").fill(today);
  await page.getByLabel("Hours per study day").fill("0.25");
  const check = button("Check schedule and priorities");
  await check.click();
  await expect(page.getByText("Select at least one study day.")).toBeVisible();
  for (const box of await page
    .getByRole("group", { name: "Study days" })
    .getByRole("checkbox")
    .all())
    await box.check();
  await check.click();
  await expect(page.getByText(/Allow at least 15 minutes/)).toBeVisible();
  const end = new Date(today);
  end.setUTCDate(end.getUTCDate() + 13);
  await page.getByLabel("Target date").fill(end.toISOString().slice(0, 10));
  await page.getByLabel("Hours per study day").fill("1");
  await check.click();
  await button("Generate draft").click();
  await expect(page.getByText("Review your draft")).toBeVisible({ timeout: 85000 });
  await expect(page.getByText("Week 2", { exact: true })).toBeVisible();
  await expect(page.getByText(/Resource not yet verified/)).toHaveCount(4);
  await page.screenshot({ path: info.outputPath("draft.png") });
  const articles = page.getByRole("article");
  await button("Edit task").first().click();
  await page.getByLabel("Task title").fill("Check container variables");
  await button("Save task").click();
  await expect(articles.first()).toContainText("Check container variables");
  await button("Move down").first().click();
  await expect(articles.nth(1)).toContainText("Check container variables");
  page.once("dialog", (dialog) => dialog.accept());
  await button("Dismiss").last().click();
  await expect(page.getByText("Dismissed tasks (1)")).toBeVisible();
  await button("Accept and save plan").click();
  await expect(page.getByText("Overall progress")).toBeVisible();
  await button("Start task").first().click();
  await expect(articles.first()).toContainText("in progress");
  await button("Mark complete").first().click();
  await expect(page.getByText("1 of 3 completed")).toBeVisible();
  await page.setViewportSize({ width: 375, height: 812 });
  await page.reload();
  await expect(page.getByText("33%")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  await page.screenshot({ path: info.outputPath("progress.png") });
  const path = page.url();
  await page.getByRole("link", { name: "Saved plans" }).click();
  await page.getByRole("link", { name: /Data Engineer/ }).click();
  await expect(page).toHaveURL(path);
  await expect(page.getByText("1 of 3 completed")).toBeVisible();
  await button("Reopen").first().click();
  await expect(page.getByText("0 of 3 completed")).toBeVisible();
});
