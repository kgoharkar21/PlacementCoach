import { randomUUID } from "node:crypto";
import { expect, test, type Page } from "@playwright/test";

function account() {
  return { email: randomUUID() + "@example.com", password: randomUUID() };
}

async function register(page: Page, student: ReturnType<typeof account>) {
  await page.goto("/register");
  await page.getByLabel("Full name").fill("Test Student");
  await page.getByLabel("Email", { exact: true }).fill(student.email);
  await page.getByLabel("Password", { exact: true }).fill(student.password);
  await page.getByLabel("Confirm password", { exact: true }).fill(student.password);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByText("Account created. Sign in to continue.")).toBeVisible();
}

async function login(page: Page, student: ReturnType<typeof account>) {
  await page.getByLabel("Email", { exact: true }).fill(student.email);
  await page.getByLabel("Password", { exact: true }).fill(student.password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
}

test("validates registration and supports password visibility", async ({ page }, info) => {
  await page.goto("/register");
  await page.screenshot({ path: info.outputPath("register.png"), fullPage: true });
  await page.getByLabel("Full name").fill("Test Student");
  await page.getByLabel("Email", { exact: true }).fill("student@example.com");
  const field = page.getByLabel("Password", { exact: true });
  await field.fill(randomUUID());
  await page.getByRole("button", { name: "Show password" }).click();
  await expect(field).toHaveAttribute("type", "text");
  await page.getByRole("button", { name: "Hide password" }).click();
  await expect(field).toHaveAttribute("type", "password");
  await page.getByLabel("Confirm password", { exact: true }).fill(randomUUID());
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("main").getByRole("alert")).toContainText("Passwords do not match");
});

test("anonymous routes, pending login and invalid credentials", async ({ page }) => {
  for (const route of ["/dashboard", "/profile"]) {
    await page.goto(route);
    await expect(page).toHaveURL(/\/login\?notice=required/);
  }
  let release!: () => void;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route("**/auth/login", async (route) => {
    await gate;
    await route.continue();
  });
  await login(page, account());
  await expect(page.getByRole("button", { name: "Signing in…" })).toBeDisabled();
  release();
  await expect(page.getByRole("main").getByRole("alert")).toContainText(
    "Email or password is incorrect.",
  );
});

test("student edits a persistent profile, reloads, signs out and signs back in", async ({
  page,
}, info) => {
  const student = account();
  await register(page, student);
  await login(page, student);
  await expect(page.getByText("Set up your profile")).toBeVisible();
  const cookie = (await page.context().cookies()).find((c) => c.name === "__Host-careerpilot");
  expect(cookie?.httpOnly && cookie.secure && cookie.sameSite === "Lax").toBe(true);
  await expect(page.getByLabel("Email", { exact: true })).toBeDisabled();
  await expect(page.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "20");
  await page.getByLabel("College or university").fill("Test University");
  await page.getByLabel("Technical skills").fill("SQL, Python");
  await page.getByLabel("Graduation year").fill("2029");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByText("Your profile has been saved.")).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("Technical skills")).toHaveValue("SQL, Python");
  await expect(page.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "50");
  await page.getByRole("link", { name: "Go to dashboard", exact: true }).click();
  await expect(page.getByText("Welcome, Test")).toBeVisible();
  await expect(page.getByText("Coming soon")).toHaveCount(8);
  await page.screenshot({ path: info.outputPath("dashboard.png"), fullPage: true });
  await page.getByRole("link", { name: "Edit profile" }).click();
  await page.getByLabel("Full name").fill("Updated Student");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByText("Your profile has been saved.")).toBeVisible();
  const secondTab = await page.context().newPage();
  await secondTab.goto("/dashboard");
  await expect(secondTab.getByText("Welcome, Updated")).toBeVisible();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/notice=logout/);
  await expect(secondTab).toHaveURL(/\/login/);
  await secondTab.close();
  await page.goto("/dashboard");
  await expect(page).toHaveURL(/\/login/);
  await login(page, student);
  await expect(page.getByText("Welcome, Updated")).toBeVisible();
});

test("mobile onboarding can be skipped and navigation remains accessible", async ({
  page,
}, info) => {
  await page.setViewportSize({ width: 375, height: 812 });
  const student = account();
  await register(page, student);
  await login(page, student);
  await page.getByText("Skip for now", { exact: false }).click();
  await expect(page.getByText("Welcome, Test")).toBeVisible();
  await page.getByRole("navigation").getByRole("link", { name: "Profile" }).click();
  await expect(page.getByLabel("Full name")).toHaveValue("Test Student");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  await page.screenshot({ path: info.outputPath("profile.png"), fullPage: true });
});

test("expired sessions cannot reopen private pages", async ({ page }) => {
  const student = account();
  await register(page, student);
  await login(page, student);
  await expect(page.getByText("Set up your profile")).toBeVisible();
  await expect(page).toHaveURL(/notice=expired/, { timeout: 18000 });
  await expect
    .poll(
      async () => (await page.context().cookies()).some((c) => c.name === "__Host-careerpilot"),
      { timeout: 18000, intervals: [1000] },
    )
    .toBe(false);
  await page.goto("/dashboard");
  await expect(page).toHaveURL(/\/login/);
  await expect(page.getByText(student.email)).toHaveCount(0);
});
