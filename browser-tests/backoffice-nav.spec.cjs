const { test, expect } = require("@playwright/test");

const baseURL = process.env.BACKOFFICE_URL;
const { SMOKE_ADMIN_EMAIL, SMOKE_ADMIN_PASSWORD } = process.env;
test.skip(!baseURL || !SMOKE_ADMIN_EMAIL || !SMOKE_ADMIN_PASSWORD, "Set BACKOFFICE_URL and SMOKE_ADMIN_* for a signed-in backoffice.");
test.use({ viewport: { width: 320, height: 640 } });

test("backoffice sections remain navigable on a narrow screen", async ({ page }) => {
  // Sign in through the shared /login page first
  await page.goto(new URL("/login", baseURL).href);
  await page.getByLabel("Email", { exact: true }).fill(SMOKE_ADMIN_EMAIL);
  await page.getByLabel("Password", { exact: true }).fill(SMOKE_ADMIN_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(/\/backoffice/);
  const routes = ["/backoffice", "/incidents", "/suppliers", "/talent-pipeline-tracker"];
  const nav = page.getByRole("navigation", { name: "Backoffice tools" });

  for (const [index, route] of routes.entries()) {
    await page.goto(new URL(route, baseURL).href);
    await expect(nav.locator('a[aria-current="page"]')).toHaveAttribute("href", route);
    for (const href of routes) {
      await expect(nav.locator(`a[href="${href}"]`)).toBeInViewport({ ratio: 1 });
    }

    const next = routes[(index + 1) % routes.length];
    await nav.locator(`a[href="${next}"]`).click();
    await expect(page).toHaveURL(new URL(next, baseURL).href);
    await expect(nav.locator('a[aria-current="page"]')).toHaveAttribute("href", next);
  }

  await page.goto(new URL("/talent-pipeline-tracker/candidates/1", baseURL).href);
  await expect(nav.locator('[aria-current="location"]')).toHaveAttribute("href", routes[3]);
});
