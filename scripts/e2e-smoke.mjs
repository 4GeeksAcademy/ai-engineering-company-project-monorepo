import assert from "node:assert/strict";

const baseUrl = (process.env.BACKOFFICE_URL || "http://127.0.0.1:3000").replace(/\/$/, "");

async function getJson(path) {
  const response = await fetch(`${baseUrl}${path}`);
  assert.equal(response.status, 200, `${path} should return HTTP 200`);
  return response.json();
}

const dashboard = await fetch(`${baseUrl}/supplier-directory.html`);
assert.equal(dashboard.status, 200, "Supplier dashboard should be served by backoffice");
assert.match(await dashboard.text(), /Register a supplier/, "Management form should load");

const sample = await getJson("/api/incidents/sample");
assert.ok(sample.total_processed > 0, "Incident API sample should contain records");

const directory = await getJson("/suppliers");
assert.ok(directory.count > 0, "Supplier API should return seeded suppliers");
assert.ok(directory.suppliers.some((supplier) => supplier.country === "UK"), "Directory should include UK suppliers");

const marker = `e2e-smoke-${Date.now()}`;
const createResponse = await fetch(`${baseUrl}/suppliers`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    name: marker,
    country: "USA",
    categories: ["clinical_software"],
    monthly_rate: 125,
    currency: "USD",
  }),
});
assert.equal(createResponse.status, 201, "Supplier should be created through backoffice proxy");
const created = await createResponse.json();

const updateResponse = await fetch(`${baseUrl}/suppliers/${created.id}`, {
  method: "PATCH",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ monthly_rate: 150 }),
});
assert.equal(updateResponse.status, 200, "Supplier rate should update through backoffice proxy");
assert.equal((await updateResponse.json()).monthly_rate, 150);

const suspendResponse = await fetch(`${baseUrl}/suppliers/${created.id}/suspend`, { method: "POST" });
assert.equal(suspendResponse.status, 200, "Supplier should suspend through backoffice proxy");
assert.equal((await suspendResponse.json()).status, "suspended");

const activateResponse = await fetch(`${baseUrl}/suppliers/${created.id}/activate`, { method: "POST" });
assert.equal(activateResponse.status, 200, "Supplier should reactivate through backoffice proxy");
assert.equal((await activateResponse.json()).status, "active");

// DELETE — permanently remove the test supplier
const deleteResponse = await fetch(`${baseUrl}/suppliers/${created.id}`, { method: "DELETE" });
assert.equal(deleteResponse.status, 204, "Supplier should be deletable through backoffice proxy");
// Verify it's gone
const afterDelete = await fetch(`${baseUrl}/suppliers/${created.id}`);
assert.equal(afterDelete.status, 404, "Deleted supplier should return 404");

console.log("E2E smoke checks passed: dashboards, incident sample, supplier list/create/update/suspend/activate/delete.");