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
  const probe = await page.request.get("/api/v1/health");
  expect(probe.ok()).toBeTruthy();
  expect(probe.headers()["x-request-id"]).toMatch(/^[0-9a-f]{32}$/);
  expect((await probe.json()).database).toBe("connected");
  expect((await page.request.get("/api/v1/ready")).status()).toBe(404);
  for (const route of ["/dashboard", "/profile", "/jobs", "/learning", "/resume-tailor", "/interviews", "/applications", "/career-assistant"]) {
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
  await expect(page.getByRole("link", { name: "Interview Coach" })).toBeVisible();
  await expect(page.getByRole("link",{name:"Application Tracker"})).toHaveAttribute("href","/applications");
  await expect(page.getByRole("link",{name:"AI Career Assistant"})).toHaveAttribute("href","/career-assistant");
  await expect(page.getByRole("link", { name: "AI Resume Tailor" })).toHaveAttribute("href", "/resume-tailor");
  await expect(page.getByRole("link", { name: "Skill Gap Analyzer" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Learning Roadmap" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Job Matcher" })).toHaveAttribute("href", "/jobs");
  await expect(page.getByRole("link", { name: "Resume Library" })).toHaveAttribute(
    "href",
    "/resumes",
  );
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
  const response = await page.reload();
  expect(response?.headers()["referrer-policy"]).toBe("no-referrer");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Skip to content" })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("main")).toBeFocused();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  await page.getByRole("navigation").getByRole("link", { name: "Profile" }).click();
  await expect(page.getByLabel("Full name")).toHaveValue("Test Student");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  await page.screenshot({ path: info.outputPath("profile.png"), fullPage: true });
});

test("expired sessions cannot reopen private pages", async ({ page }) => {
  test.setTimeout(45000);
  const student = account();
  await register(page, student);
  await login(page, student);
  await expect(page.getByText("Set up your profile")).toBeVisible();
  await expect(page).toHaveURL(/notice=expired/, { timeout: 32000 });
  await expect
    .poll(
      async () => (await page.context().cookies()).some((c) => c.name === "__Host-careerpilot"),
      { timeout: 32000, intervals: [1000] },
    )
    .toBe(false);
  await page.goto("/dashboard");
  await expect(page).toHaveURL(/\/login/);
  await expect(page.getByText(student.email)).toHaveCount(0);
});

async function openLibrary(page: Page) {
  const student = account();
  await register(page, student);
  await login(page, student);
  await page.getByText("Skip for now", { exact: false }).click();
  await page.getByRole("link", { name: "Resume Library" }).click();
  await expect(page.getByText("No resumes yet")).toBeVisible();
}
async function uploadResume(page: Page) {
  await expect(page.getByLabel("Resume PDF")).toBeEnabled();
  await page.getByLabel("Resume PDF").setInputFiles(process.env.TEST_RESUME_PATH!);
  const preview = page.waitForResponse((res) => res.url().endsWith("/preview"), { timeout: 9000 });
  await page.getByRole("button", { name: "Upload PDF" }).click();
  await expect(page.getByText("Needs review · Automatic extraction")).toBeVisible({
    timeout: 8000,
  });
  const response = await preview;
  expect(response.status()).toBe(200);
  expect(response.headers()["content-type"]).toBe("application/pdf");
  expect(response.headers()["cache-control"]).toContain("no-store");
}
test("resume upload, review, version history, private trash and recovery", async ({
  page,
}, info) => {
  await openLibrary(page);
  await page.getByRole("link", { name: "Upload resume" }).click();
  let release!: () => void;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route(
    "**/api/v1/resumes",
    async (route) => {
      await gate;
      await route.continue();
    },
    { times: 1 },
  );
  const upload = uploadResume(page);
  await expect(page.getByRole("progressbar", { name: "Upload progress" })).toBeVisible();
  release();
  await upload;
  const original = page.url();
  const preview = await page.getByTitle("Original PDF").getAttribute("src");
  await expect(page.getByLabel("Full name")).toHaveValue("Sample Student");
  await expect(page.getByLabel("Technical skills")).toHaveValue("SQL\nGit");
  await page.getByLabel("Full name").fill("Corrected Student");
  await page.getByRole("textbox", { name: "Description", exact: true }).fill("Updated project");
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page.getByText("Draft saved.")).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("Full name")).toHaveValue("Corrected Student");
  await expect(page.getByRole("textbox", { name: "Description", exact: true })).toHaveValue(
    "Updated project",
  );
  await page.getByRole("button", { name: "Confirm details" }).click();
  await expect(page.getByText("Ready · Confirmed")).toBeVisible();
  await page.screenshot({ path: info.outputPath("resume.png") });
  await page.getByText("Original extracted text").click();
  await expect(page.locator("pre")).toContainText("Sample Student");
  expect((await (await page.request.get(preview!)).body()).subarray(0, 5).toString()).toBe("%PDF-");
  await page.getByRole("link", { name: "Upload new version" }).click();
  await uploadResume(page);
  await expect(page.getByLabel("Full name")).toHaveValue("Sample Student");
  await page.getByRole("link", { name: "Version history" }).click();
  await expect(page.getByRole("link", { name: "View details" })).toHaveCount(2);
  await expect(page.getByText("Version 2 is current.", { exact: false })).toBeVisible();
  page.on("dialog", (dialog) => dialog.accept());
  await page.getByText("Delete version").first().click();
  await expect(page.getByText("Version 1 is current.", { exact: false })).toBeVisible();
  await page.getByText("Restore version").click();
  await expect(page.getByText("Version 2 is current.", { exact: false })).toBeVisible();
  await page.getByRole("link", { name: "Resume Library" }).click();
  await page.getByRole("button", { name: "Delete resume" }).click();
  await expect(page.getByText("No resumes yet")).toBeVisible();
  expect((await page.request.get(preview!)).status()).toBe(404);
  await page.getByRole("link", { name: "Trash" }).click();
  await page.getByText("Restore resume").click();
  await expect(page.getByText("Trash is empty")).toBeVisible();
  await page.goto(original);
  await expect(page.getByLabel("Full name")).toHaveValue("Corrected Student");
  await expect(page.getByText("Ready · Confirmed")).toBeVisible();
});

test("mobile resume validation, failed save and corrections", async ({ page }, info) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await openLibrary(page);
  await page.getByRole("link", { name: "Upload resume" }).click();
  const input = page.getByLabel("Resume PDF");
  await expect(input).toBeEnabled();
  await input.setInputFiles({
    name: "file.txt",
    mimeType: "text/plain",
    buffer: Buffer.from("invalid"),
  });
  await expect(page.getByRole("main").getByRole("alert")).toContainText("Choose a PDF");
  await input.setInputFiles({
    name: "file.pdf",
    mimeType: "application/pdf",
    buffer: Buffer.from("invalid"),
  });
  await page.getByRole("button", { name: "Upload PDF" }).click();
  await expect(page.getByRole("main").getByRole("alert")).toContainText("damaged or unreadable");
  await uploadResume(page);
  await page.screenshot({ path: info.outputPath("mobile-resume.png") });
  await page.getByLabel("Phone").fill("invalid");
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page.getByRole("main").getByRole("alert")).toContainText("phone");
  await page.getByLabel("Phone").fill("");
  await page.getByRole("button", { name: "Add project" }).click();
  await page.getByLabel("Title", { exact: true }).last().fill("Verified project");
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page.getByText("Draft saved.")).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("Title", { exact: true }).last()).toHaveValue("Verified project");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
});

test("anonymous visitors cannot open resumes or request original files", async ({ page }) => {
  const path = "/resumes/" + randomUUID() + "/versions/" + randomUUID();
  for (const route of ["/resumes", "/resumes/upload", path]) {
    await page.goto(route);
    await expect(page).toHaveURL(/\/login\?notice=required/);
  }
  expect((await page.request.get("/api/v1" + path + "/preview")).status()).toBe(401);
});
