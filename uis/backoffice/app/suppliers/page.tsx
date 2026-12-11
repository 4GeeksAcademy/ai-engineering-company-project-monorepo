"use client";

import { useState, useCallback, useEffect } from "react";

/**
 * Supplier Directory management page.
 *
 * A React/TSX replacement for the API-served HTML dashboard.
 * Provides authentication, supplier management (create, update,
 * activate/suspend, delete), and filtering/search.
 *
 * API dependency: Supplier API (port 8002 or configured proxy).
 */

interface Supplier {
  id: number;
  name: string;
  country: string;
  categories: string[];
  monthly_rate: number;
  currency: string;
  status: string;
  compliance_agreement: string | null;
  contract_renewal_date: string | null;
  contact_email: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

const VALID_CATEGORIES = [
  "medical_supplies", "laboratory_services", "pharmaceutical",
  "clinical_software", "it_infrastructure", "hr_and_payroll_software",
  "cleaning_and_facilities", "patient_communication",
  "billing_and_coding_software", "training_platforms",
];

function categoryLabel(value: string): string {
  return value.replaceAll("_", " ").replace(/\b\w/g, (l) => l.toUpperCase());
}

export default function SuppliersPage() {
  const [apiBase, setApiBase] = useState(
    process.env.NEXT_PUBLIC_SUPPLIER_API_URL || ""
  );
  const [accessToken, setAccessToken] = useState("");
  useEffect(() => {
    setApiBase(localStorage.getItem("supplier_api_base") ?? process.env.NEXT_PUBLIC_SUPPLIER_API_URL ?? "");
    setAccessToken(localStorage.getItem("supplier_token") || "");
  }, []);
  const [email, setEmail] = useState("");
  const [loginError, setLoginError] = useState("");
  const [loginPending, setLoginPending] = useState(false);
  const [isRegistering, setIsRegistering] = useState(false);

  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [error, setError] = useState("");
  const [loaded, setLoaded] = useState(false);
  const [loading, setLoading] = useState(false);

  // Filters
  const [searchTerm, setSearchTerm] = useState("");
  const [countryFilter, setCountryFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  // Create form
  const [formMessage, setFormMessage] = useState("");
  const [formError, setFormError] = useState(false);

  // Inline CRUD errors (replaces window.alert)
  const [crudError, setCrudError] = useState("");

  // ── Helpers ──────────────────────────────────────────────

  const apiRequest = useCallback(async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
    const headers = new Headers(options.headers || {});
    headers.set("Content-Type", "application/json");
    if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
    const url = `${(apiBase || "/supplier-api").replace(/\/$/, "")}${path}`;
    const response = await fetch(url, { ...options, headers });
    if (!response.ok) {
      const body = await response.json().catch(() => null);
      const detail = body?.detail || body?.message || `Request failed (${response.status})`;
      if (response.status === 401) {
        setAccessToken("");
        localStorage.removeItem("supplier_token");
        setLoginError("Your session expired. Please sign in again.");
      }
      throw new Error(detail);
    }
    return response.status === 204 ? null as T : response.json() as Promise<T>;
  }, [accessToken, apiBase]);

  const loadSuppliers = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError("");
    try {
      const data = await apiRequest<{ suppliers: Supplier[]; count: number }>("/suppliers");
      setSuppliers(data.suppliers || []);
      setLoaded(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load suppliers.");
    } finally {
      setLoading(false);
    }
  }, [accessToken, apiRequest]);

  useEffect(() => {
    void loadSuppliers();
  }, [loadSuppliers]);

  // ── Auth ─────────────────────────────────────────────────

  const handleLogin = useCallback(async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setLoginPending(true);
    setLoginError("");
    try {
      const form = event.currentTarget;
      const formData = new FormData(form);
      const emailValue = String(formData.get("email") || "").trim();
      const passwordValue = String(formData.get("password") || "");

      if (isRegistering) {
        const headers: Record<string, string> = {};
        const registrationSecret = String(formData.get("registration_secret") || "").trim();
        if (registrationSecret) headers["X-Registration-Secret"] = registrationSecret;
        await apiRequest("/users", {
          method: "POST",
          headers,
          body: JSON.stringify({
            email: emailValue,
            password: passwordValue,
            name: String(formData.get("name") || ""),
          }),
        });
      }

      const result = await apiRequest<{ access_token: string }>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email: emailValue, password: passwordValue }),
      });
      setAccessToken(result.access_token);
      setEmail(emailValue);
      localStorage.setItem("supplier_token", result.access_token);
      localStorage.setItem("supplier_api_base", apiBase);
      setLoginError("");
    } catch (err) {
      setLoginError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setLoginPending(false);
    }
  }, [isRegistering, apiBase, apiRequest]);

  // ── CRUD ─────────────────────────────────────────────────

  async function handleCreate(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormMessage("");
    setFormError(false);
    const form = event.currentTarget;
    const formData = new FormData(form);
    const country = String(formData.get("country") || "USA");
    const payload = {
      name: String(formData.get("name") || ""),
      country,
      categories: [String(formData.get("category") || "clinical_software")],
      monthly_rate: Number(formData.get("monthly_rate") || 0),
      currency: country === "USA" ? "USD" : "GBP",
      compliance_agreement: String(formData.get("compliance_agreement") || "") || null,
      contact_email: String(formData.get("contact_email") || "") || null,
      contract_renewal_date: String(formData.get("contract_renewal_date") || "") || null,
      notes: String(formData.get("notes") || "") || null,
    };
    try {
      await apiRequest("/suppliers", { method: "POST", body: JSON.stringify(payload) });
      setFormMessage("Supplier added successfully.");
      form.reset();
      loadSuppliers();
    } catch (err) {
      setFormError(true);
      setFormMessage(err instanceof Error ? err.message : "Could not add supplier.");
    }
  }

  function showCrudError(message: string) {
    setCrudError(message);
    setTimeout(() => setCrudError(""), 8000);
  }

  async function handleUpdateRate(supplierId: number, rate: number) {
    try {
      await apiRequest(`/suppliers/${supplierId}`, {
        method: "PATCH",
        body: JSON.stringify({ monthly_rate: rate }),
      });
      loadSuppliers();
    } catch (err) {
      showCrudError(`Rate update failed: ${err instanceof Error ? err.message : "Unknown error"}`);
    }
  }

  async function handleToggleStatus(supplier: Supplier) {
    const action = supplier.status === "active" ? "suspend" : "activate";
    try {
      await apiRequest(`/suppliers/${supplier.id}/${action}`, { method: "POST" });
      loadSuppliers();
    } catch (err) {
      showCrudError(`Status change failed: ${err instanceof Error ? err.message : "Unknown error"}`);
    }
  }

  async function handleDelete(supplier: Supplier) {
    if (!confirm(`Permanently delete ${supplier.name}? This cannot be undone.`)) return;
    try {
      await apiRequest(`/suppliers/${supplier.id}`, { method: "DELETE" });
      loadSuppliers();
    } catch (err) {
      showCrudError(`Delete failed: ${err instanceof Error ? err.message : "Unknown error"}`);
    }
  }

  // ── Logout ───────────────────────────────────────────────
  function handleLogout() {
    setAccessToken("");
    localStorage.removeItem("supplier_token");
    setSuppliers([]);
    setLoaded(false);
  }

  // ── Filtering ────────────────────────────────────────────
  function getFilteredSuppliers(): Supplier[] {
    const term = searchTerm.trim().toLowerCase();
    return suppliers.filter((s) => {
      const searchable = [s.name, s.country, s.contact_email, ...(s.categories || [])]
        .join(" ").toLowerCase();
      return (!term || searchable.includes(term))
        && (!countryFilter || s.country === countryFilter)
        && (!categoryFilter || s.categories.includes(categoryFilter))
        && (!statusFilter || s.status === statusFilter);
    });
  }

  // ── Render ──
  const visible = getFilteredSuppliers();

  return (
    <div className="space-y-6">
      {!accessToken ? (
        // ── Auth card ──
        <section className="mx-auto max-w-xl rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm">
          <h2 className="mb-2 text-xl font-semibold">
            {isRegistering ? "Create a supplier directory account" : "Sign in to the supplier directory"}
          </h2>
          <form className="space-y-4" onSubmit={handleLogin}>
            <label className="block text-sm font-medium">
              API URL
              <input
                className="mt-1 block w-full rounded-md border border-[var(--color-border)] bg-[var(--color-card)] p-2"
                type="url"
                value={apiBase}
                onChange={(e) => setApiBase(e.target.value)}
                placeholder="Use the backoffice proxy"
                aria-describedby="supplier-api-help2"
              />
              <span id="supplier-api-help2" className="mt-1 block text-xs font-normal text-[var(--color-text-muted)]">
                Leave blank to use the backoffice proxy, or enter an absolute Supplier API URL.
              </span>
            </label>
            <label className="block text-sm font-medium">
              Email
              <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] bg-[var(--color-card)] p-2" type="email" name="email" autoComplete="username" required />
            </label>
            <label className="block text-sm font-medium">
              Password
              <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] bg-[var(--color-card)] p-2" type="password" name="password" autoComplete={isRegistering ? "new-password" : "current-password"} minLength={8} required />
            </label>
            {isRegistering && (
              <>
                <label className="block text-sm font-medium">
                  Your name
                  <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] bg-[var(--color-card)] p-2" type="text" name="name" autoComplete="name" />
                </label>
                <label className="block text-sm font-medium">
                  Invitation secret (if required)
                  <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] bg-[var(--color-card)] p-2" type="text" name="registration_secret" autoComplete="off" />
                </label>
              </>
            )}
            {loginError && <p className="text-sm text-red-700" role="alert">{loginError}</p>}
            <div className="flex flex-wrap items-center gap-3">
              <button className="rounded-lg bg-[var(--color-primary)] px-5 py-2.5 font-medium text-white" type="submit" disabled={loginPending}>
                {loginPending ? "Please wait…" : isRegistering ? "Create account" : "Sign in"}
              </button>
              <button
                className="rounded-md border border-[var(--color-border)] px-4 py-2 text-sm"
                type="button"
                onClick={() => { setIsRegistering(!isRegistering); setLoginError(""); }}
              >
                {isRegistering ? "Back to sign in" : "Create account"}
              </button>
            </div>
          </form>
        </section>
      ) : (
        <>
          {/* ── Account bar ── */}
          <div className="flex items-center justify-between rounded-lg border border-[var(--color-border)] bg-[var(--color-card)] px-4 py-3">
            <span className="text-sm text-[var(--color-text-muted)]">
              Signed in as {email || (accessToken ? "authenticated user" : "")}
            </span>
            <button className="rounded-md border border-[var(--color-border)] px-3 py-1.5 text-sm" onClick={handleLogout} type="button">
              Sign out
            </button>
          </div>

          {/* ── Create supplier form ── */}
          <section className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm">
            <h2 className="text-lg font-semibold mb-3">Register a supplier</h2>
            <form onSubmit={handleCreate}>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                <label className="block text-sm font-medium">
                  Supplier name
                  <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2" name="name" required maxLength={160} />
                </label>
                <label className="block text-sm font-medium">
                  Country
                  <select className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2" name="country" required>
                    <option value="USA">USA</option>
                    <option value="UK">UK</option>
                  </select>
                </label>
                <label className="block text-sm font-medium">
                  Category
                  <select className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2" name="category" required>
                    {VALID_CATEGORIES.map((c) => (
                      <option key={c} value={c}>{categoryLabel(c)}</option>
                    ))}
                  </select>
                </label>
                <label className="block text-sm font-medium">
                  Monthly rate
                  <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2" name="monthly_rate" type="number" min="0.01" step="0.01" required />
                </label>
                <label className="block text-sm font-medium">
                  Compliance agreement
                  <select className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2" name="compliance_agreement">
                    <option value="">Not applicable / unknown</option>
                    <option>BAA</option><option>DPA</option><option>both</option>
                  </select>
                </label>
                <label className="block text-sm font-medium">
                  Contact email
                  <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2" name="contact_email" type="email" />
                </label>
                <label className="block text-sm font-medium">
                  Renewal date
                  <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2" name="contract_renewal_date" type="date" />
                </label>
                <label className="block text-sm font-medium sm:col-span-2">
                  Notes
                  <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2" name="notes" maxLength={1000} />
                </label>
              </div>
              {formMessage && (
                <p className={`mt-3 text-sm ${formError ? "text-red-700" : "text-emerald-700"}`} role="status">
                  {formMessage}
                </p>
              )}
              <button className="mt-3 rounded-lg bg-[var(--color-primary)] px-5 py-2.5 font-medium text-white" type="submit">
                Add supplier
              </button>
            </form>
          </section>

          {/* ── Filters ── */}
          <div className="flex flex-wrap gap-3 items-center">
            <input
              className="rounded-md border border-[var(--color-border)] p-2 flex-1"
              type="search"
              placeholder="Search suppliers, categories, or email"
              value={searchTerm}
              onInput={(e) => setSearchTerm((e.target as HTMLInputElement).value)}
            />
            <select className="rounded-md border border-[var(--color-border)] p-2" value={countryFilter} onChange={(e) => setCountryFilter(e.target.value)}>
              <option value="">All countries</option>
              <option value="USA">USA</option>
              <option value="UK">UK</option>
            </select>
            <select className="rounded-md border border-[var(--color-border)] p-2" value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)}>
              <option value="">All categories</option>
              {VALID_CATEGORIES.map((c) => (
                <option key={c} value={c}>{categoryLabel(c)}</option>
              ))}
            </select>
            <select className="rounded-md border border-[var(--color-border)] p-2" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
              <option value="">All statuses</option>
              <option value="active">Active</option>
              <option value="suspended">Suspended</option>
            </select>
          </div>

          {/* ── Supplier count ── */}
          <div className="flex items-center justify-between">
            <strong>Suppliers</strong>
            <span className="text-sm text-[var(--color-text-muted)]">
              {loading ? "Loading…" : `${visible.length} of ${suppliers.length} suppliers`}
            </span>
          </div>

          {/* ── CRUD error notification ── */}
          {crudError && (
            <div className="rounded-xl border border-red-200 p-4 text-red-700" role="alert">
              <strong>Error:</strong> {crudError}
            </div>
          )}

          {/* ── Error state ── */}
          {error && !loading && (
            <div className="rounded-xl border border-red-200 p-4 text-red-700">
              <strong>Error:</strong> {error}
              <p className="mt-2 text-sm">
                Make sure the Supplier API is running and reachable at{" "}
                <code className="text-xs">{apiBase || "/supplier-api"}</code>.
              </p>
              <button
                className="mt-2 rounded-md border border-[var(--color-border)] px-3 py-1 text-sm"
                onClick={loadSuppliers}
                type="button"
              >
                Retry
              </button>
            </div>
          )}

          {/* ── Empty state ── */}
          {loaded && !loading && visible.length === 0 && !error && (
            <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-8 text-center text-[var(--color-text-muted)]">
              {suppliers.length === 0
                ? "No suppliers in the directory yet. Add your first supplier above."
                : "No suppliers match these filters."}
            </div>
          )}

          {/* ── Table ── */}
          {loaded && !loading && visible.length > 0 && (
            <div className="overflow-x-auto rounded-xl border border-[var(--color-border)] shadow-sm">
              <table className="min-w-full text-sm border-collapse">
                <thead className="bg-[var(--color-bg)]">
                  <tr>
                    <th className="px-3 py-2 text-left font-medium border-b border-[var(--color-border)] uppercase text-xs tracking-wider">Supplier</th>
                    <th className="px-3 py-2 text-left font-medium border-b border-[var(--color-border)] uppercase text-xs tracking-wider">Country</th>
                    <th className="px-3 py-2 text-left font-medium border-b border-[var(--color-border)] uppercase text-xs tracking-wider">Category</th>
                    <th className="px-3 py-2 text-left font-medium border-b border-[var(--color-border)] uppercase text-xs tracking-wider">Monthly rate</th>
                    <th className="px-3 py-2 text-left font-medium border-b border-[var(--color-border)] uppercase text-xs tracking-wider">Status</th>
                    <th className="px-3 py-2 text-left font-medium border-b border-[var(--color-border)] uppercase text-xs tracking-wider">Agreement</th>
                    <th className="px-3 py-2 text-left font-medium border-b border-[var(--color-border)] uppercase text-xs tracking-wider">Renewal</th>
                    <th className="px-3 py-2 text-left font-medium border-b border-[var(--color-border)] uppercase text-xs tracking-wider">Manage</th>
                  </tr>
                </thead>
                <tbody>
                  {visible.map((supplier) => (
                    <tr key={supplier.id} className="border-b border-[var(--color-border)] hover:bg-[var(--color-bg)]">
                      <td className="px-3 py-2">
                        <div className="font-semibold text-[var(--color-text)]">{supplier.name}</div>
                        {supplier.contact_email && (
                          <div className="text-xs text-[var(--color-text-muted)]">{supplier.contact_email}</div>
                        )}
                      </td>
                      <td className="px-3 py-2">{supplier.country}</td>
                      <td className="px-3 py-2">{supplier.categories.map(categoryLabel).join(", ")}</td>
                      <td className="px-3 py-2 font-mono">
                        {new Intl.NumberFormat("en-US", { style: "currency", currency: supplier.currency }).format(supplier.monthly_rate)}
                      </td>
                      <td className="px-3 py-2">
                        <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-medium ${
                          supplier.status === "active"
                            ? "bg-emerald-100 text-emerald-800"
                            : "bg-amber-100 text-amber-800"
                        }`}>
                          {supplier.status === "active" ? "Active" : "Suspended"}
                        </span>
                      </td>
                      <td className="px-3 py-2">{supplier.compliance_agreement || "—"}</td>
                      <td className="px-3 py-2">{supplier.contract_renewal_date || "—"}</td>
                      <td className="px-3 py-2">
                        <div className="flex items-center gap-1 flex-wrap">
                          <form
                            className="flex items-center gap-1"
                            onSubmit={(event) => {
                              event.preventDefault();
                              const rate = Number(new FormData(event.currentTarget).get("monthly_rate"));
                              void handleUpdateRate(supplier.id, rate);
                            }}
                          >
                            <input
                              type="number"
                              name="monthly_rate"
                              min="0.01"
                              step="0.01"
                              required
                              defaultValue={supplier.monthly_rate}
                              aria-label={`Monthly rate for ${supplier.name}`}
                              className="w-20 rounded border border-[var(--color-border)] p-1 text-xs"
                            />
                            <button type="submit" className="text-xs rounded border px-2 py-1 bg-[var(--color-primary)] text-white">
                              Save
                            </button>
                          </form>
                          <button
                            className={`text-xs rounded border px-2 py-1 ${
                              supplier.status === "active"
                                ? "border-amber-300 text-amber-700 bg-white"
                                : "border-emerald-300 text-emerald-700 bg-white"
                            }`}
                            onClick={() => handleToggleStatus(supplier)}
                          >
                            {supplier.status === "active" ? "Suspend" : "Activate"}
                          </button>
                          <button
                            className="text-xs rounded border border-red-300 text-red-700 px-2 py-1 bg-white"
                            onClick={() => handleDelete(supplier)}
                          >Delete</button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </div>
  );
}
