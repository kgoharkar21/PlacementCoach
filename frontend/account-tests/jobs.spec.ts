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

async function analyzeConfirmedVersion(page: Page) {
  // Confirmation returns before indexing finishes. Only retry that specific refusal.
  let name = "Save and analyze";
  await expect
    .poll(
      async () => {
        const [response] = await Promise.all([
          page.waitForResponse(
            (r) => r.url().endsWith("/analyze") && r.request().method() === "POST",
          ),
          page.getByRole("button", { name, exact: true }).click(),
        ]);
        if (response.status() === 409 && (await response.json()).code === "index_pending") {
          await expect(page.getByRole("main").getByRole("alert")).toContainText(
            "wait for indexing",
          );
          name = "Analyze job";
          return false;
        }
        expect(response.status()).toBe(202);
        return true;
      },
      { timeout: 30000, intervals: [1000, 2000, 4000] },
    )
    .toBe(true);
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
  await analyzeConfirmedVersion(page);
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
  await analyzeConfirmedVersion(page);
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

test("tailored resume, failed quiz, exact pass, private files and new locked version", async ({
  page,
}, info) => {
  test.setTimeout(245000);
  page.setDefaultTimeout(15000);
  const button = (name: string) => page.getByRole("button", { name, exact: true });
  for (const path of ["/resume-tailor", "/resume-tailor/" + randomUUID()]) {
    await page.goto(path);
    await expect(page).toHaveURL(/login\?notice=required/);
  }
  await signIn(page);
  await page.goto("/resumes/upload");
  await confirmResume(page);
  await page.goto("/jobs/new");
  await page.getByLabel("Job title").fill("Python Developer");
  await page
    .getByRole("textbox", { name: "Job description", exact: true })
    .fill("Required skills: Python\nPreferred skills: Rust");
  await selectVersion(page, 1);
  await analyzeConfirmedVersion(page);
  await expect(page.getByRole("link", { name: "Tailor this resume" })).toBeVisible({
    timeout: 85000,
  });
  await page.goto("/dashboard");
  await page.getByRole("link", { name: "AI Resume Tailor" }).click();
  await page.getByRole("link", { name: /sample.pdf/ }).click();
  await page.getByRole("radio", { name: /Python Developer/ }).check();
  await button("Generate tailored resume").click();
  await expect(page.getByText("Ready · Version 1")).toBeVisible({ timeout: 90000 });
  const original = page.url();
  await expect(page.getByRole("article")).toContainText("Library");
  await expect(page.getByRole("article")).not.toContainText("Rust");
  await page.getByText("Inspect supporting evidence").click();
  await expect(page.getByText(/confirmed extraction/).first()).toBeVisible();
  await page.getByText("Inspect supporting evidence").click();
  await page.getByText("Review job alignment").click();
  await expect(page.getByText(/Rust —/)).toContainText("Unverified");
  await expect(page.getByText("Downloads locked")).toBeVisible();
  await page.screenshot({ path: info.outputPath("preview.png") });
  const root = "/api/v1/resume-tailors/" + original.split("/").pop();
  for (const fmt of ["pdf", "docx"])
    expect((await page.request.get(root + "/download/" + fmt)).status()).toBe(403);
  const quiz = await page.request.get(root + "/quiz");
  expect(quiz.status()).toBe(200);
  expect(await quiz.text()).not.toMatch(/answer_key|correct|explanation/);
  async function take(score: number) {
    const questions = page.getByRole("group").filter({ has: page.getByRole("radio") });
    await expect(questions).toHaveCount(5);
    // Read the same visible project, skill, layout and alignment as a student.
    const preview = page.getByRole("article");
    for (let i = 0; i < 5; i++) {
      const q = questions.nth(i);
      const prompt = await q.locator("legend").innerText();
      let entry: string;
      if (prompt.includes("technology entry")) {
        entry = (
          await preview
            .getByText(/^Technologies —/)
            .first()
            .innerText()
        ).split(" — ")[1];
      } else if (prompt.includes("under Skills")) {
        entry = (
          await preview
            .locator("div")
            .filter({
              has: page.getByRole("heading", { name: "Skills", exact: true }),
            })
            .locator("h2 + p")
            .innerText()
        ).split(", ")[0];
      } else if (prompt.includes("section leads")) {
        entry = await preview.getByRole("heading").first().innerText();
      } else {
        const requirement = prompt.match(/R\d+/)?.[0];
        expect(requirement).toBeTruthy();
        entry = await page
          .getByText(new RegExp("^" + requirement + " ·"))
          .locator("strong")
          .innerText();
      }
      const choices = (await q.locator("label").allInnerTexts()).map((s) => s.trim());
      expect(choices).toContain(entry);
      const selection = i < score ? entry : choices.find((label) => label !== entry)!;
      await q.getByRole("radio", { name: selection, exact: true }).check();
    }
    await button("Submit answers").click();
  }
  await button("Take five-question quiz").click();
  await expect(page.getByText("0 of 5 answered")).toBeVisible();
  await button("Submit answers").click();
  await expect(page.getByRole("radio").first()).toBeFocused();
  await take(3);
  await expect(page.getByText("3/5 · Try again")).toBeVisible();
  await expect(page.getByText("Downloads locked")).toBeVisible();
  for (const fmt of ["pdf", "docx"])
    expect((await page.request.get(root + "/download/" + fmt)).status()).toBe(403);
  await button("Retake quiz").click();
  await take(4);
  await expect(page.getByText("4/5 · Passed", { exact: true })).toBeVisible();
  await expect(page.getByText("Downloads unlocked")).toBeVisible();
  for (const fmt of ["pdf", "docx"]) {
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      button(fmt.toUpperCase()).click(),
    ]);
    expect(download.suggestedFilename()).toBe("resume-v1." + fmt);
    expect(await download.failure()).toBeNull();
  }
  await button("Regenerate with saved settings").click();
  await expect(page.getByText("Ready · Version 2")).toBeVisible({ timeout: 90000 });
  await expect(page.getByText("Downloads locked")).toBeVisible();
  const regenerated = "/api/v1/resume-tailors/" + page.url().split("/").pop();
  expect(regenerated).not.toBe(root);
  for (const fmt of ["pdf", "docx"])
    expect((await page.request.get(regenerated + "/download/" + fmt)).status()).toBe(403);
  await page.setViewportSize({ width: 375, height: 812 });
  await button("Take five-question quiz").click();
  await expect(page.getByRole("radio")).toHaveCount(20);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  await page.screenshot({ path: info.outputPath("retake.png"), fullPage: true });
  await page.getByRole("link", { name: "All tailored versions" }).click();
  await page.getByRole("link", { name: /Python Developer · Version 1/ }).click();
  await expect(page).toHaveURL(original);
  await expect(page.getByText("Downloads unlocked")).toBeVisible();
  await button("View attempt history").click();
  await page.getByRole("button", { name: /3\/5 · Failed/ }).click();
  await expect(page.getByText("3/5 · Try again")).toBeVisible();
  await expect(page.getByText("A passing attempt keeps this version unlocked.")).toBeVisible();
  await page.getByText("Edit sections", { exact: true }).click();
  await page.getByLabel("Lead section").selectOption("Projects");
  await page.getByRole("checkbox", { name: "Achievements", exact: true }).uncheck();
  await button("Create edited version").click();
  await expect(page.getByText("Ready · Version 3")).toBeVisible({ timeout: 90000 });
  await expect(page.getByText("Downloads locked")).toBeVisible();
  await expect(page.getByRole("article").getByRole("heading").first()).toHaveText("Projects");
  await expect(page.getByRole("article")).not.toContainText("Example award");
  await page.getByRole("link", { name: "View match report" }).click();
  await page.getByRole("link", { name: "Tailor this resume" }).click();
  await expect(page.getByRole("radio", { name: /Python Developer/ })).toHaveCount(1);
});
