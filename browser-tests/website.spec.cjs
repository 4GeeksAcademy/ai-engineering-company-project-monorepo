const { test, expect } = require("@playwright/test");

test("homepage renders key sections and links to the enquiry form", async ({ page }) => {
  const pageErrors = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));

  await page.goto("/");
  await expect(page).toHaveTitle(/HealthCore/);
  await expect(page.getByRole("heading", { level: 1, name: "Healthcare that fits your life" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Our US Clinics" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Request an appointment" })).toHaveAttribute("href", "application.html");

  await expect.poll(() => pageErrors).toEqual([]);
});

test("homepage language switch translates content and can switch back", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("button", { name: "Switch language to Spanish" })).toBeEnabled();
  await page.getByRole("button", { name: "Switch language to Spanish" }).click();

  await expect(page.locator("html")).toHaveAttribute("lang", "es");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Atención médica a tu medida");

  await page.getByRole("button", { name: "Cambiar idioma a inglés" }).click();
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Healthcare that fits your life");
});

test("homepage fits a mobile viewport without horizontal overflow", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");

  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  const dimensions = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    content: document.documentElement.scrollWidth
  }));
  expect(dimensions.content).toBeLessThanOrEqual(dimensions.viewport);
});

test("enquiry form validates required fields and updates errors in Spanish", async ({ page }) => {
  await page.goto("/application.html");
  await page.getByRole("button", { name: "Submit enquiry" }).click();

  await expect(page.locator("#form-status")).toContainText("Please correct the highlighted fields");
  await expect(page.locator("#first_name-error")).toBeVisible();
  await expect(page.locator("#first_name")).toHaveAttribute("aria-invalid", "true");

  await page.getByRole("button", { name: "Cambiar a español" }).click();
  await expect(page.locator("html")).toHaveAttribute("lang", "es");
  await expect(page.locator("#first_name-error")).toContainText("El nombre debe contener");
  await expect(page.locator("#form-status")).toContainText("Corrige los campos resaltados");
});

test("enquiry form reveals conditional inputs and accepts a valid submission", async ({ page }) => {
  await page.goto("/application.html");

  await page.getByLabel("First name *").fill("Taylor");
  await page.getByLabel("Last name *").fill("Morgan");
  await page.getByLabel("Date of birth *").fill("1990-01-15");
  await page.getByLabel("Email address *").fill("taylor@example.com");
  await page.getByLabel("Phone number *").fill("+1 305 555 0191");
  await page.getByLabel("Preferred language *").selectOption("English");
  await page.getByLabel("Preferred clinic *").selectOption("HealthCore Miami");

  const preferredDate = await page.locator("#preferred_date").getAttribute("min");
  await page.getByLabel("Preferred date *").fill(preferredDate);
  await page.getByLabel("Preferred time of day *").selectOption("morning");
  await page.getByLabel("Service needed *").selectOption("Primary Care");

  await page.getByRole("radio", { name: "No", exact: true }).first().check();
  await expect(page.locator("#patient-id-wrap")).toBeVisible();
  await page.getByRole("radio", { name: "Yes", exact: true }).last().check();
  await expect(page.locator("#insurance-fields")).toBeVisible();
  await page.getByLabel("Insurance provider *").fill("Example Health");
  await page.getByLabel("Member ID *").fill("ABC12345");
  await page.getByLabel("Brief description of your health concern *").fill("I would like to arrange a routine primary care consultation.");
  await page.getByLabel("I consent to HealthCore contacting me about this enquiry. *").check();

  await page.getByRole("button", { name: "Submit enquiry" }).click();
  await expect(page.locator("#success-banner")).toBeVisible();
  await expect(page.locator("#success-banner")).toContainText("Thank you for reaching out to HealthCore");
  await expect(page.locator("#patient-enquiry-form")).toBeHidden();
});