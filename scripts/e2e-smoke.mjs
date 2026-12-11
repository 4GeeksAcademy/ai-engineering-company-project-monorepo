import assert from "node:assert/strict";

const baseUrl = (process.env.BACKOFFICE_URL || "http://127.0.0.1:3000").replace(/\/$/, "");
const email = process.env.SMOKE_ADMIN_EMAIL;
const password = process.env.SMOKE_ADMIN_PASSWORD;
assert.ok(email && password, "Set SMOKE_ADMIN_EMAIL and SMOKE_ADMIN_PASSWORD for an isolated test instance.");

const page = await fetch(`${baseUrl}/suppliers`);
assert.equal(page.status, 200);
assert.match(page.headers.get("content-type") || "", /text\/html/);
assert.match(await page.text(), /Sign in to the supplier directory/i);

let token;
async function request(path, method = "GET", status = 200, body) {
  const response = await fetch(`${baseUrl}${path}`, {
    method,
    headers: {
      ...(token && { Authorization: `Bearer ${token}` }),
      ...(body && { "Content-Type": "application/json" }),
    },
    body: JSON.stringify(body),
    redirect: "error",
  });
  assert.equal(response.status, status, `${method} ${path}: expected ${status}, received ${response.status}`);
  if (status === 204) return;
  assert.match(response.headers.get("content-type") || "", /application\/json/, `${path} must return JSON`);
  return response.json();
}

const suppliers = "/supplier-api/suppliers";
await request(suppliers, "GET", 401);
({ access_token: token } = await request("/supplier-api/auth/login", "POST", 200, { email, password }));
assert.ok(token, "Login should return a bearer token");

const sample = await request("/api/incidents/sample");
assert.ok(sample.total_processed > 0, "Incident sample should contain records");
const directory = await request(suppliers);
assert.ok(directory.suppliers.some((supplier) => supplier.country === "UK"), "Expected seeded UK suppliers");

const created = await request(suppliers, "POST", 201, {
  name: `e2e-smoke-${Date.now()}`,
  country: "USA",
  categories: ["clinical_software"],
  monthly_rate: 125,
  currency: "USD",
});
assert.ok(Number.isInteger(created.id), "Create must return a supplier ID");
const path = `${suppliers}/${created.id}`;
try {
  assert.equal((await request(path, "PATCH", 200, { monthly_rate: 150 })).monthly_rate, 150);
  assert.equal((await request(`${path}/suspend`, "POST")).status, "suspended");
  assert.equal((await request(`${path}/activate`, "POST")).status, "active");
} finally {
  await request(path, "DELETE", 204);
}
await request(path, "GET", 404);
console.log("Passed: supplier page, sign-in, incident sample, supplier list/create/update/suspend/activate/delete.");
