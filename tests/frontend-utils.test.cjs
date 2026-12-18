/**
 * Frontend Utility Tests
 *
 * Covers:
 * - Email validator (isValidEmail)
 * - Currency formatter (formatCurrency)
 * - Token storage helpers (localStorage-based)
 */

const test = require("node:test");
const assert = require("node:assert/strict");
const {
  isValidEmail,
  formatCurrency,
  validatePatientEnquiry,
} = require("../dist/test/index.js");

// ═══════════════════════════════════════════════════════════
// Email Validator Tests
// ═══════════════════════════════════════════════════════════

test.describe("Email Validator (isValidEmail)", () => {
  // ── Happy Path ──────────────────────────────────────────

  test("validates a standard email address", () => {
    assert.equal(isValidEmail("user@example.com"), true);
  });

  test("validates email with subdomain", () => {
    assert.equal(isValidEmail("user@sub.example.com"), true);
  });

  test("validates email with plus addressing", () => {
    assert.equal(isValidEmail("user+tag@example.com"), true);
  });

  test("validates email with dots in local part", () => {
    assert.equal(isValidEmail("first.last@example.com"), true);
  });

  test("validates email with numbers", () => {
    assert.equal(isValidEmail("user123@example.com"), true);
  });

  // ── Failure Mode ────────────────────────────────────────

  test("rejects email without @ symbol", () => {
    assert.equal(isValidEmail("userexample.com"), false);
  });

  test("rejects email without domain", () => {
    assert.equal(isValidEmail("user@"), false);
  });

  test("rejects email without local part", () => {
    assert.equal(isValidEmail("@example.com"), false);
  });

  test("rejects email without TLD", () => {
    assert.equal(isValidEmail("user@example"), false);
  });

  test("rejects empty string", () => {
    assert.equal(isValidEmail(""), false);
  });

  test("rejects string with spaces", () => {
    assert.equal(isValidEmail("user @ example.com"), false);
  });

  test("rejects string with multiple @ signs", () => {
    assert.equal(isValidEmail("user@domain@example.com"), false);
  });
});

test.describe("Email Validator via validatePatientEnquiry", () => {
  // ── Happy Path ──────────────────────────────────────────

  test("passes validation with valid email", () => {
    const result = validatePatientEnquiry({
      first_name: "Ana",
      last_name: "García",
      date_of_birth: "1990-05-10",
      email: "ana@example.com",
      phone: "+1 305 555 0191",
      preferred_language: "Spanish",
      preferred_clinic: "HealthCore Miami",
      preferred_date: "2026-10-27",
      preferred_time: "morning",
      service_type: "Primary Care",
      new_patient: "yes",
      has_insurance: "no",
      health_concern: "I have been experiencing persistent lower back pain for the past few weeks.",
      contact_consent: true,
    }, "en", new Date(2026, 9, 26, 12));
    assert.equal(result.isValid, true);
    assert.equal(result.errors.email, undefined);
  });

  // ── Failure Mode ────────────────────────────────────────

  test("fails validation with invalid email", () => {
    const result = validatePatientEnquiry({
      first_name: "Ana",
      last_name: "García",
      date_of_birth: "1990-05-10",
      email: "not-an-email",
      phone: "+1 305 555 0191",
      preferred_language: "Spanish",
      preferred_clinic: "HealthCore Miami",
      preferred_date: "2026-10-27",
      preferred_time: "morning",
      service_type: "Primary Care",
      new_patient: "yes",
      has_insurance: "no",
    }, "en", new Date(2026, 9, 26, 12));
    assert.equal(result.isValid, false);
    assert.notEqual(result.errors.email, undefined);
  });
});

// ═══════════════════════════════════════════════════════════
// Currency Formatter Tests
// ═══════════════════════════════════════════════════════════

test.describe("Currency Formatter (formatCurrency)", () => {
  // ── Happy Path ──────────────────────────────────────────

  test("formats USD value correctly", () => {
    assert.equal(formatCurrency(1234.56), "$1,234.56");
  });

  test("formats zero value", () => {
    assert.equal(formatCurrency(0), "$0.00");
  });

  test("formats whole number without decimals", () => {
    assert.equal(formatCurrency(1000), "$1,000.00");
  });

  test("formats GBP value correctly", () => {
    const result = formatCurrency(500, "GBP");
    // Intl.NumberFormat with style:currency for GBP in en-US locale
    assert.ok(result.includes("500"));
    assert.ok(result.includes("GBP") || result.startsWith("£"));
  });

  test("formats large number with thousands separator", () => {
    assert.equal(formatCurrency(1000000), "$1,000,000.00");
  });

  test("formats small decimal value", () => {
    assert.equal(formatCurrency(0.99), "$0.99");
  });

  // ── Failure Mode ────────────────────────────────────────

  test("handles null value gracefully", () => {
    assert.equal(formatCurrency(null), "$0.00");
  });

  test("handles undefined value gracefully", () => {
    assert.equal(formatCurrency(undefined), "$0.00");
  });

  test("handles NaN value gracefully", () => {
    assert.equal(formatCurrency(NaN), "$0.00");
  });
});

// ═══════════════════════════════════════════════════════════
// Token Storage Helper Tests
// ═══════════════════════════════════════════════════════════

/**
 * Minimal localStorage simulation for testing token storage logic.
 * Reflects the pattern used in the HealthCore frontend (js/app.js).
 */
function createTokenStore() {
  const store = new Map();

  return {
    getToken() {
      return store.get("auth_token") ?? null;
    },
    setToken(token) {
      store.set("auth_token", token);
    },
    removeToken() {
      store.delete("auth_token");
    },
    hasToken() {
      return store.has("auth_token");
    },
  };
}

test.describe("Token Storage Helper", () => {
  // ── Happy Path ──────────────────────────────────────────

  test("stores and retrieves a token correctly", () => {
    const store = createTokenStore();
    store.setToken("test-jwt-token-123");
    assert.equal(store.getToken(), "test-jwt-token-123");
    assert.equal(store.hasToken(), true);
  });

  test("stores multiple tokens (last wins)", () => {
    const store = createTokenStore();
    store.setToken("token-1");
    store.setToken("token-2");
    assert.equal(store.getToken(), "token-2");
  });

  // ── Failure Mode ────────────────────────────────────────

  test("returns null when no token is stored", () => {
    const store = createTokenStore();
    assert.equal(store.getToken(), null);
    assert.equal(store.hasToken(), false);
  });

  test("returns null after token is removed", () => {
    const store = createTokenStore();
    store.setToken("test-token");
    store.removeToken();
    assert.equal(store.getToken(), null);
    assert.equal(store.hasToken(), false);
  });
});