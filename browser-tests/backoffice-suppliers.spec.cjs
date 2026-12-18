const { test, expect } = require("@playwright/test");

const { BACKOFFICE_URL, SMOKE_ADMIN_EMAIL, SMOKE_ADMIN_PASSWORD } = process.env;
test.skip(!BACKOFFICE_URL || !SMOKE_ADMIN_EMAIL || !SMOKE_ADMIN_PASSWORD, "Requires an isolated seeded backoffice and smoke admin.");
test.use({ trace: "off" });

test("admin signs in through the proxy and edits a supplier after reload", async ({ page }) => {
  // Sign in through the shared /login page
  await page.goto(new URL("/login", BACKOFFICE_URL).href);
  await page.getByLabel("Email", { exact: true }).fill(SMOKE_ADMIN_EMAIL);
  await page.getByLabel("Password", { exact: true }).fill(SMOKE_ADMIN_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(/\/backoffice/);
  await page.goto(new URL("/suppliers", BACKOFFICE_URL).href);
  await expect(page.getByRole("table")).toBeVisible();
  await page.reload();
  await expect(page.getByRole("table")).toBeVisible();

  const name = `browser-smoke-${Date.now()}`;
  await page.getByLabel("Supplier name").fill(name);
  await page.getByLabel("Monthly rate", { exact: true }).fill("125");
  await page.getByRole("button", { name: "Add supplier" }).click();
  await expect(page.getByRole("status")).toHaveText("Supplier added successfully.");
  const row = page.getByRole("row").filter({ has: page.getByText(name, { exact: true }) });
  await row.getByRole("spinbutton").fill("150");
  await row.getByRole("button", { name: "Save" }).click();
  await expect(row.getByText("$150.00", { exact: true })).toBeVisible();
  await row.getByRole("button", { name: "Suspend" }).click();
  await expect(row.getByText("Suspended", { exact: true })).toBeVisible();
  page.once("dialog", (dialog) => dialog.accept());
  await row.getByRole("button", { name: "Delete" }).click();
  await expect(page.getByRole("table")).toBeVisible();
  await expect(row).toHaveCount(0);
});
