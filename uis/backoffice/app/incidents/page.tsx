"use client";

import { useCallback, useEffect, useState } from "react";

// ── Types ──────────────────────────────────────────────────

interface RecordRow {
  incident_id: string;
  date: string;
  clinic_id: string;
  country: string;
  category: string;
  description: string;
  status: string;
  satisfaction_score: string | null;
}

interface AnalysisResult {
  total_processed: number;
  valid_count: number;
  invalid_count: number;
  invalid_breakdown: Record<string, number>;
  category_breakdown: Record<string, number>;
  status_breakdown: Record<string, number>;
  country_breakdown: Record<string, number>;
  satisfaction: {
    scored_count: number;
    total_closed: number;
    average_score: number;
    score_distribution: Record<string, number>;
  } | null;
  records: RecordRow[];
}

type PageState = "idle" | "loading" | "done" | "error";

const API_BASE = process.env.NEXT_PUBLIC_INCIDENT_API_URL || '';

const CATEGORY_ORDER = [
  "APPOINTMENT",
  "BILLING",
  "CLINICAL_CARE",
  "ACCESSIBILITY",
  "ADMINISTRATIVE",
];
const STATUS_ORDER = ["OPEN", "CLOSED", "DISCARDED"];
const COUNTRY_ORDER = ["US", "UK"];
const SCORE_LABELS: Record<number, string> = {
  1: "Very dissatisfied",
  2: "Dissatisfied",
  3: "Neutral",
  4: "Satisfied",
  5: "Very satisfied",
};

// ── Helpers ────────────────────────────────────────────────

function pct(part: number, total: number): string {
  if (!total) return "0.0%";
  return ((part / total) * 100).toFixed(1) + "%";
}

// ── Component ──────────────────────────────────────────────

export default function IncidentsPage() {
  const [accessToken, setAccessToken] = useState("");
  const [email, setEmail] = useState("");
  const [supplierApiUrl, setSupplierApiUrl] = useState(
    process.env.NEXT_PUBLIC_SUPPLIER_API_URL || ""
  );
  const [loginError, setLoginError] = useState("");
  const [loginPending, setLoginPending] = useState(false);
  const [state, setState] = useState<PageState>("idle");
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [errorMsg, setErrorMsg] = useState("");
  const [fileName, setFileName] = useState("");

  const authenticatedFetch = useCallback(async (url: string, init: RequestInit = {}) => {
    const headers = new Headers(init.headers);
    headers.set("Authorization", `Bearer ${accessToken}`);
    // Add timeout protection
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 15000);
    try {
      const response = await fetch(url, { ...init, headers, signal: controller.signal });
      if (response.status === 401) {
        setAccessToken("");
        setResult(null);
        setState("idle");
        setLoginError("Your sign-in expired or was revoked. Please sign in again.");
      }
      return response;
    } finally {
      clearTimeout(timeoutId);
    }
  }, [accessToken]);

  const handleLogin = useCallback(async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setLoginPending(true);
    setLoginError("");
    try {
      const credentials = new URLSearchParams({ username: email, password: String(new FormData(event.currentTarget).get("password") || "") });
      const response = await fetch(`${(supplierApiUrl || "/supplier-api").replace(/\/$/, "")}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: credentials,
      });
      const body = await response.json().catch(() => null);
      if (!response.ok) {
        throw new Error(body?.detail || `Sign-in failed (${response.status})`);
      }
      setAccessToken(body.access_token);
      setLoginError("");
    } catch (error) {
      setLoginError(error instanceof Error ? error.message : "Could not sign in.");
    } finally {
      setLoginPending(false);
    }
  }, [email, supplierApiUrl]);

  // ── Auto-load sample CSV on mount ──
  useEffect(() => {
    if (!accessToken) return;
    const loadSample = async () => {
      try {
        const res = await authenticatedFetch(`${API_BASE}/api/incidents/sample`);
        if (res.ok) {
          const data: AnalysisResult = await res.json();
          setResult(data);
          setFileName("incidents-healthcore.csv");
          setState("done");
        } else if (res.status === 403) {
          setErrorMsg("Incident analysis is restricted to administrator accounts.");
          setState("error");
        } else if (res.status >= 500) {
          const body = await res.json().catch(() => null);
          setErrorMsg(body?.detail || "Incident service is unavailable. Check that it can reach the Supplier API identity service.");
          setState("error");
        }
      } catch (err) {
        setErrorMsg(err instanceof Error ? err.message : "Could not load the sample analysis.");
        setState("error");
      }
    };

    loadSample();
  }, [accessToken, authenticatedFetch]);

  const handleUpload = useCallback(async (file: File) => {
    if (!accessToken) return;
    if (!file.name.endsWith(".csv")) {
      setErrorMsg("Please select a CSV file.");
      setState("error");
      return;
    }

    setState("loading");
    setFileName(file.name);
    setErrorMsg("");

    try {
      const formData = new FormData();
      formData.append("file", file);

      const res = await authenticatedFetch(`${API_BASE}/api/incidents/analyze`, {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const body = await res.json().catch(() => null);
        throw new Error(
          body?.detail ?? `Server responded with ${res.status}`
        );
      }

      const data: AnalysisResult = await res.json();
      setResult(data);
      setState("done");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "An unexpected error occurred.");
      setState("error");
    }
  }, [accessToken, authenticatedFetch]);

  const handleDrop = useCallback(
    (e: React.DragEvent<HTMLDivElement>) => {
      e.preventDefault();
      const file = e.dataTransfer.files[0];
      if (file) handleUpload(file);
    },
    [handleUpload]
  );

  const handleInputChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) handleUpload(file);
    },
    [handleUpload]
  );

  const handleDownload = useCallback(async () => {
    try {
      const res = await authenticatedFetch(
        `${API_BASE}/api/incidents/results/export`
      );
      if (!res.ok) {
        const body = await res.json().catch(() => null);
        throw new Error(body?.detail || `Download failed (${res.status})`);
      }
      const csvText = await res.text();
      // Use a universally-supported data URL approach to trigger download
      const dataUrl = `data:text/csv;charset=utf-8,${encodeURIComponent(csvText)}`;
      const a = document.createElement("a");
      a.href = dataUrl;
      a.download = "incident-analysis-results.csv";
      a.style.display = "none";
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not download results.");
      setState("error");
    }
  }, [authenticatedFetch]);

  // ── Render ──

  return (
    <div className="space-y-8">
      {!accessToken ? (
        <section className="mx-auto max-w-xl rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm">
          <h2 className="mb-2 text-xl font-semibold">Administrator sign in</h2>
          <p className="mb-5 text-sm text-[var(--color-text-muted)]">
            Sign in with an administrator account to access incident analysis. The Supplier Directory API verifies your account and role.
          </p>
          <form className="space-y-4" onSubmit={handleLogin}>
            <label className="block text-sm font-medium">
              Supplier API URL
              <input
                className="mt-1 block w-full rounded-md border border-[var(--color-border)] bg-[var(--color-card)] p-2"
                type="url"
                value={supplierApiUrl}
                onChange={(event) => setSupplierApiUrl(event.target.value)}
                placeholder="Use the backoffice proxy"
                aria-describedby="supplier-api-help"
              />
              <span id="supplier-api-help" className="mt-1 block text-xs font-normal text-[var(--color-text-muted)]">
                Leave blank to use the backoffice proxy, or enter an absolute Supplier API URL.
              </span>
            </label>
            <label className="block text-sm font-medium">
              Email
              <input
                className="mt-1 block w-full rounded-md border border-[var(--color-border)] bg-[var(--color-card)] p-2"
                type="email"
                autoComplete="username"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
              />
            </label>
            <label className="block text-sm font-medium">
              Password
              <input
                className="mt-1 block w-full rounded-md border border-[var(--color-border)] bg-[var(--color-card)] p-2"
                type="password"
                name="password"
                autoComplete="current-password"
                required
              />
            </label>
            {loginError && <p className="text-sm text-red-700" role="alert">{loginError}</p>}
            <button
              className="rounded-lg bg-[var(--color-primary)] px-5 py-2.5 font-medium text-white hover:brightness-110 disabled:opacity-60"
              type="submit"
              disabled={loginPending}
            >
              {loginPending ? "Signing in…" : "Sign in"}
            </button>
          </form>
        </section>
      ) : (
        <>
          <div className="flex items-center justify-between rounded-lg border border-[var(--color-border)] bg-[var(--color-card)] px-4 py-3">
            <span className="text-sm text-[var(--color-text-muted)]">Signed in as {email}</span>
            <button
              className="rounded-md border border-[var(--color-border)] px-3 py-1.5 text-sm hover:bg-[var(--color-bg)]"
              onClick={() => { setAccessToken(""); setResult(null); setState("idle"); }}
              type="button"
            >Sign out</button>
          </div>
      {/* Upload Zone */}
      <section
        className="border-2 border-dashed border-[var(--color-border)] rounded-xl p-10 text-center cursor-pointer transition hover:border-[var(--color-primary)] bg-[var(--color-card)]"
        onDrop={handleDrop}
        onDragOver={(e) => e.preventDefault()}
        onClick={() => document.getElementById("file-input")?.click()}
      >
        <div className="text-4xl mb-2">📄</div>
        <p className="font-medium text-lg">
          Drop your CSV file here, or click to browse
        </p>
        <p className="text-sm text-[var(--color-text-muted)] mt-1">
          Must be a CSV with columns: incident_id, date, clinic_id,
          country, category, description, status, patient_id, satisfaction_score
        </p>
        <input
          id="file-input"
          type="file"
          accept=".csv"
          className="hidden"
          onChange={handleInputChange}
        />
      </section>

      {/* Loading */}
      {state === "loading" && (
        <div className="text-center py-8 text-[var(--color-text-muted)]">
          <div className="animate-spin w-8 h-8 border-4 border-[var(--color-primary)] border-t-transparent rounded-full mx-auto mb-3" />
          <p>Analyzing {fileName}…</p>
        </div>
      )}

      {/* Error */}
      {state === "error" && (
        <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-xl p-4 text-red-700 dark:text-red-300">
          <strong>Error:</strong> {errorMsg}
          <div className="mt-2 flex gap-2">
            <button
              className="rounded-md border border-[var(--color-border)] px-3 py-1 text-sm"
              onClick={() => { setState("idle"); setErrorMsg(""); }}
              type="button"
            >
              Try again
            </button>
            <span className="text-xs text-[var(--color-text-muted)]">
              If the problem persists, contact support.
            </span>
          </div>
        </div>
      )}

      {/* Results */}
      {state === "done" && result && (
        <>
          {/* Totals */}
          <section className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl p-6">
            <h2 className="text-lg font-semibold mb-4">Summary</h2>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <StatCard
                label="Total Records"
                value={result.total_processed}
                color="text-sky-600 dark:text-sky-400"
              />
              <StatCard
                label="Valid"
                value={result.valid_count}
                color="text-emerald-600 dark:text-emerald-400"
              />
              <StatCard
                label="Invalid"
                value={result.invalid_count}
                color="text-rose-600 dark:text-rose-400"
              />
            </div>
          </section>

          {/* Invalid breakdown */}
          {result.invalid_count > 0 && (
            <section className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl p-6">
              <h2 className="text-lg font-semibold mb-3">
                Invalid Records Breakdown
              </h2>
              <ul className="space-y-1 text-sm">
                {Object.entries(result.invalid_breakdown).map(
                  ([rule, count]) => (
                    <li key={rule} className="flex justify-between">
                      <span>{rule}</span>
                      <span className="font-mono">{count}</span>
                    </li>
                  )
                )}
              </ul>
            </section>
          )}

          {/* Category breakdown */}
          <BreakdownSection
            title="Breakdown by Category"
            data={result.category_breakdown}
            order={CATEGORY_ORDER}
            total={result.valid_count}
          />

          {/* Status breakdown */}
          <BreakdownSection
            title="Breakdown by Status"
            data={result.status_breakdown}
            order={STATUS_ORDER}
            total={result.valid_count}
          />

          {/* Country breakdown */}
          <BreakdownSection
            title="Breakdown by Country"
            data={result.country_breakdown}
            order={COUNTRY_ORDER}
            total={result.valid_count}
          />

          {/* Satisfaction */}
          {result.satisfaction && (
            <section className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl p-6">
              <h2 className="text-lg font-semibold mb-3">
                Satisfaction Index (closed cases)
              </h2>
              <p className="text-sm text-[var(--color-text-muted)] mb-3">
                Scored cases: {result.satisfaction.scored_count} of{" "}
                {result.satisfaction.total_closed} &middot; Average score:{" "}
                {result.satisfaction.average_score.toFixed(2)} / 5.00
              </p>
              <div className="space-y-1 text-sm">
                {[1, 2, 3, 4, 5].map((score) => {
                  const count =
                    result.satisfaction!.score_distribution[String(score)] ?? 0;
                  const maxCount = Math.max(
                    ...Object.values(result.satisfaction!.score_distribution)
                  );
                  const barWidth =
                    maxCount > 0 ? (count / maxCount) * 100 : 0;

                  return (
                    <div key={score} className="flex items-center gap-2">
                      <span className="w-32 shrink-0 text-right text-[var(--color-text-muted)]">
                        {SCORE_LABELS[score]}
                      </span>
                      <div className="flex-1 bg-gray-200 dark:bg-gray-700 rounded h-5 overflow-hidden">
                        <div
                          className="bg-[var(--color-primary)] h-full rounded transition-all"
                          style={{ width: `${barWidth}%` }}
                        />
                      </div>
                      <span className="font-mono w-8 text-right">{count}</span>
                    </div>
                  );
                })}
              </div>
            </section>
          )}

          {/* Records Data Table */}
          <section className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl p-6">
            <h2 className="text-lg font-semibold mb-3">
              All Records ({result.records.length} rows)
            </h2>
            <p className="text-sm text-[var(--color-text-muted)] mb-3">
              Patient IDs omitted for PHI compliance. Scroll horizontally to
              see all columns.
            </p>
            <div className="overflow-x-auto max-h-96 overflow-y-auto border border-[var(--color-border)] rounded-lg">
              <table className="min-w-full text-xs border-collapse">
                <thead className="sticky top-0 bg-[var(--color-card)]">
                  <tr>
                    <th className="px-2 py-1 text-left font-medium border-b border-[var(--color-border)]">ID</th>
                    <th className="px-2 py-1 text-left font-medium border-b border-[var(--color-border)]">Date</th>
                    <th className="px-2 py-1 text-left font-medium border-b border-[var(--color-border)]">Clinic</th>
                    <th className="px-2 py-1 text-left font-medium border-b border-[var(--color-border)]">Country</th>
                    <th className="px-2 py-1 text-left font-medium border-b border-[var(--color-border)]">Category</th>
                    <th className="px-2 py-1 text-left font-medium border-b border-[var(--color-border)]">Description</th>
                    <th className="px-2 py-1 text-left font-medium border-b border-[var(--color-border)]">Status</th>
                    <th className="px-2 py-1 text-left font-medium border-b border-[var(--color-border)]">Score</th>
                  </tr>
                </thead>
                <tbody>
                  {result.records.map((row) => (
                    <tr
                      key={row.incident_id}
                      className="border-b border-[var(--color-border)] hover:bg-[var(--color-primary-light)]/10"
                    >
                      <td className="px-2 py-1 font-mono">{row.incident_id}</td>
                      <td className="px-2 py-1 font-mono">{row.date}</td>
                      <td className="px-2 py-1 font-mono">{row.clinic_id}</td>
                      <td className="px-2 py-1">{row.country}</td>
                      <td className="px-2 py-1">{row.category}</td>
                      <td className="px-2 py-1 max-w-64 truncate" title={row.description}>
                        {row.description}
                      </td>
                      <td className="px-2 py-1">{row.status}</td>
                      <td className="px-2 py-1 font-mono text-center">
                        {row.satisfaction_score ?? "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          {/* Download */}
          <div className="text-center">
            <button
              onClick={handleDownload}
              className="inline-flex items-center gap-2 px-6 py-3 bg-[var(--color-primary)] text-white rounded-lg font-medium hover:brightness-110 transition"
            >
              ⬇ Download Results CSV
            </button>
          </div>
        </>
      )}
        </>
      )}
    </div>
  );
}

// ── Sub-components ─────────────────────────────────────────

function StatCard({
  label,
  value,
  color,
}: {
  label: string;
  value: number;
  color: string;
}) {
  return (
    <div className="border border-[var(--color-border)] rounded-lg p-4 text-center">
      <p className="text-sm text-[var(--color-text-muted)]">{label}</p>
      <p className={`text-3xl font-bold ${color}`}>{value}</p>
    </div>
  );
}

function BreakdownSection({
  title,
  data,
  order,
  total,
}: {
  title: string;
  data: Record<string, number>;
  order: string[];
  total: number;
}) {
  const maxCount = Math.max(...order.map((k) => data[k] ?? 0), 1);

  return (
    <section className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl p-6">
      <h2 className="text-lg font-semibold mb-3">{title}</h2>
      <div className="space-y-2">
        {order.map((key) => {
          const count = data[key] ?? 0;
          const barWidth = maxCount > 0 ? (count / maxCount) * 100 : 0;
          return (
            <div key={key} className="flex items-center gap-3">
              <span className="w-32 shrink-0 text-sm font-medium">{key}</span>
              <div className="flex-1 bg-gray-200 dark:bg-gray-700 rounded h-6 overflow-hidden">
                <div
                  className="bg-[var(--color-primary-light)] h-full rounded transition-all"
                  style={{ width: `${barWidth}%` }}
                />
              </div>
              <span className="font-mono text-sm w-16 text-right">
                {count}
                <span className="text-[var(--color-text-muted)]">
                  {" "}
                  ({pct(count, total)})
                </span>
              </span>
            </div>
          );
        })}
      </div>
    </section>
  );
}
