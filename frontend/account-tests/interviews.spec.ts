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
  await page.waitForURL("**/login?notice=registered");
  await expect(page.getByText("Account created. Sign in to continue.")).toBeVisible();
  await page.getByLabel("Email", { exact: true }).fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.getByText("Skip for now").click();
  await expect(page.getByText("Welcome, Example")).toBeVisible();
}

test("private interview, resume, evaluate and approve practice", async ({ page }) => {
  test.setTimeout(850000);
  await signIn(page);
  await page.getByRole("link", { name: "Interview Coach" }).click();
  await expect(page.getByText(/No completed interviews/)).toBeVisible();
  await page.getByRole("link", { name: "New interview" }).click();
  await page.getByLabel("Interview source").selectOption("");
  await page.getByRole("combobox", { name: "Target role" }).fill("Data Analyst");
  await page.getByLabel("Interview type").selectOption("technical");
  await page.getByLabel("Difficulty").selectOption("beginner");
  await page.getByLabel("Focus topics").fill("SQL");
  await page.getByText("How will my answers be reviewed?").click();
  await expect(page.getByText(/Each criterion earns/)).toBeVisible();
  await page.getByLabel("Questions (5–10)").fill("4");
  await page.getByRole("button", { name: "Start interview" }).click();
  await expect(page.locator("input[name=count]:invalid")).toHaveCount(1);
  await page.getByLabel("Questions (5–10)").fill("5");
  await page.getByRole("button", { name: "Start interview" }).click();
  await expect(page.getByText("Preparing questions")).toBeVisible({ timeout: 15000 });
  await expect(page.getByText("Question 1 of 5")).toBeVisible({ timeout: 170000 });
  const url = page.url();
  await page.setViewportSize({ width: 375, height: 790 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.screenshot({ path: test.info().outputPath("question.png"), fullPage: true });
  const input = page.getByLabel("Your answer");
  const submit = page.getByRole("button", { name: "Submit answer" });
  await expect(submit).toBeDisabled();
  const answer =
    "SQL is a declarative language. You say which rows you want instead of writing a loop. " +
    "For example, SELECT name FROM customers WHERE city = 'Pune' returns the names of customers in Pune.";
  await input.fill(answer);
  await page.route("**/answers", (route) => route.abort(), { times: 1 });
  await submit.click();
  await expect(page.getByText(/Unable to reach/)).toBeVisible();
  await expect(input).toHaveValue(answer);
  await submit.click();
  await expect(page.getByText("Question 2 of 5")).toBeVisible();
  await page.reload();
  await expect(page.getByText("Question 2 of 5")).toBeVisible();
  await page.getByRole("link", { name: "Interview history" }).click();
  await page.getByRole("link", { name: /Resume · 1\/5/ }).click();
  await expect(page).toHaveURL(url);
  for (const [i, text] of [
    "I would test an empty table and compare row counts with a known example.",
    "I don't know",
    "I would inspect the query plan and compare index scans to full scans.",
    "I would check that null values are handled explicitly in the filter.",
  ].entries()) {
    await expect(page.getByText("Question " + (i + 2) + " of 5")).toBeVisible();
    await input.fill(text);
    await page
      .getByRole("button", { name: i === 3 ? "Submit and evaluate" : "Submit answer" })
      .click();
  }
  await expect(page.getByText("Evaluating your answers")).toBeVisible({ timeout: 15000 });
  const outcome = page.getByRole("heading", { name: /Interview feedback|Evaluation paused/ });
  await expect(outcome).toBeVisible({
    timeout: 620000,
  });
  await expect(outcome).toHaveText("Interview feedback");
  await expect(page.getByText("One possible revision")).toHaveCount(5);
  await expect(page.getByText(answer, { exact: false }).first()).toBeVisible();
  await expect(page.getByText("5 questions answered")).toBeVisible();
  const score = page.getByText(/^\d+\/100$/, { exact: true });
  await expect(score).toBeVisible();
  const points = Number((await score.innerText()).split("/")[0]);
  expect(points).toBeGreaterThan(0);
  expect(points).toBeLessThanOrEqual(80);
  await expect(page.getByText(/\/10 · (low|medium) confidence/)).toHaveCount(5);
  await page.screenshot({ path: test.info().outputPath("summary.png") });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(
    true,
  );
  await page.getByRole("button", { name: "Add to Learning" }).click();
  await expect(page.getByText("Added to Learning")).toBeVisible();
  await page.getByRole("link", { name: "Interview practice", exact: true }).click();
  await page.getByRole("button", { name: "Mark complete" }).click();
  await expect(page.getByRole("button", { name: "Reopen task" })).toBeVisible();
  await page.getByRole("link", { name: "Interview history" }).click();
  await page.getByRole("link", { name: /Data Analyst/ }).click();
  await expect(page).toHaveURL(url);
  await expect(page.getByText("5 questions answered")).toBeVisible();
});
