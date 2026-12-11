const { test, expect } = require("@playwright/test");

const baseURL = process.env.BACKOFFICE_URL;
test.skip(!baseURL, "Set BACKOFFICE_URL to the running backoffice.");
test.use({ viewport: { width: 320, height: 640 } });

test("backoffice sections remain navigable on a narrow screen", async ({ page }) => {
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
