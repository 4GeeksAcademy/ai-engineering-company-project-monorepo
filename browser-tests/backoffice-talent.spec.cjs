const { test, expect } = require("@playwright/test");
const { candidateList } = require("../uis/backoffice/tests/fixtures/candidate-list.cjs");

const baseURL = process.env.BACKOFFICE_URL;
test.skip(!baseURL, "Set BACKOFFICE_URL to the running backoffice.");

test("Talent Pipeline renders a paginated list without pages", async ({ page }) => {
  await page.route(url => url.pathname.endsWith("/records"), route =>
    route.fulfill({ json: candidateList })
  );
  await page.goto(new URL("/talent-pipeline-tracker", baseURL).href);

  await expect(page.getByText("3 candidates", { exact: true })).toBeVisible();
  const row = page.getByRole("link", { name: /Test Candidate/ });
  await expect(row).toHaveAttribute("href", "/talent-pipeline-tracker/candidates/fixture-1");
  await expect(row).toContainText("In progress");
  await expect(row).toContainText("Technical interview");
});

test("Talent Pipeline renders the API list and opens a candidate", async ({ page }) => {
  const records = page.waitForResponse(response =>
    response.request().method() === "GET" && new URL(response.url()).pathname.endsWith("/records")
  );
  await page.goto(new URL("/talent-pipeline-tracker", baseURL).href);
  const response = await records;
  expect(response.ok()).toBe(true);
  const { data, total } = await response.json();
  await expect(page.getByText(`${total} candidate${total === 1 ? "" : "s"}`, { exact: true })).toBeVisible();
  if (!data.length) {
    await expect(page.getByText("No candidates yet. Add your first candidate!")).toBeVisible();
    return;
  }
  const first = data[0];
  const link = page.locator(`a[href="/talent-pipeline-tracker/candidates/${first.id}"]`);
  await expect(link).toContainText(first.full_name);
  await link.click();
  await expect(page.getByRole("heading", { name: first.full_name, exact: true })).toBeVisible();
});
