import { expect, test } from "@playwright/test";

const baseURL = process.env.UI_URL ?? "http://127.0.0.1:3217";

test.use({ baseURL });

test("supplier form opens and closes after its dynamic load", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.addInitScript(() => localStorage.setItem("brasaland_token", "test-token"));
  await page.route("**/auth/me", (route) => route.fulfill({ json: { role: "user" } }));
  await page.route("**/api/suppliers", (route) => route.fulfill({ json: [] }));
  await page.route("**/telemetry/events", (route) => route.fulfill({ json: {} }));
  await page.goto("/suppliers");
  await expect(page.getByText("No hay proveedores que coincidan con los filtros.")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Registrar proveedor" })).toHaveCount(0);
  await page.getByRole("button", { name: "+ Nuevo proveedor" }).click();
  await expect(page.getByRole("heading", { name: "Registrar proveedor" })).toBeVisible();
  await page.getByRole("button", { name: "Cancelar" }).click();
  await expect(page.getByRole("heading", { name: "Registrar proveedor" })).toHaveCount(0);
  expect(errors).toEqual([]);
});

test("incident metrics render after the summary arrives", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  let releaseSummary: () => void = () => {};
  const summaryReady = new Promise<void>((resolve) => { releaseSummary = resolve; });
  await page.route("**/api/incidents/summary", async (route) => {
    await summaryReady;
    await route.fulfill({ json: {
      total: 3,
      by_status: { open: 3 },
      by_category: { equipment_failure: 3 },
      by_origin: { branch: 3 },
      by_branch: { central: 3 },
    } });
  });
  await page.route("**/api/incidents", (route) => route.fulfill({ json: [] }));
  await page.route("**/telemetry/events", (route) => route.fulfill({ json: {} }));
  await page.goto("/incidents");
  await expect(page.getByText("Cargando estadísticas...")).toBeVisible();
  releaseSummary();
  await expect(page.getByRole("heading", { name: "3 incidencias registradas" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Por estado" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Por sede" })).toBeVisible();
  expect(errors).toEqual([]);
});