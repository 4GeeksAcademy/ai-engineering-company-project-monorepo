"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { AuthGate } from "@/components/auth-gate";
import { Sidebar } from "@/components/sidebar";
import { ApiRequestError, authFetch, readApiResponse } from "@/lib/auth";
import "../operations.css";

type EventVolumeRow = { date: string; event_type: string; event_count: number };
type ErrorRateRow = { date: string; event_type: string; total_events: number; error_events: number; error_rate: number };
type LatencyRow = { date: string; average_ms: number; p95_ms: number };

type TelemetryReport = {
  period: { from: string; to: string };
  metrics: {
    events_per_day: EventVolumeRow[];
    error_rate_by_type: ErrorRateRow[];
    latency_by_day: LatencyRow[];
  };
};

function toDateTimeLocal(value: string): string {
  if (!value) return "";
  const date = new Date(value);
  const offset = date.getTimezoneOffset() * 60000;
  return new Date(date.getTime() - offset).toISOString().slice(0, 16);
}

export default function TelemetryPage() {
  const [report, setReport] = useState<TelemetryReport | null>(null);
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadReport = useCallback(async (from?: string, to?: string) => {
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams();
      if (from) params.set("start_date", new Date(from).toISOString());
      if (to) params.set("end_date", new Date(to).toISOString());
      const query = params.size ? `?${params.toString()}` : "";
      const response = await authFetch(`/telemetry/report${query}`);
      const nextReport = await readApiResponse<TelemetryReport>(response, "Unable to load the telemetry report.");
      setReport(nextReport);
      setStartDate(toDateTimeLocal(nextReport.period.from));
      setEndDate(toDateTimeLocal(nextReport.period.to));
    } catch (cause) {
      setError(cause instanceof ApiRequestError ? cause.message : "Unable to load the telemetry report.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadReport();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [loadReport]);

  function submitPeriod(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void loadReport(startDate, endDate);
  }

  return (
    <AuthGate>
      <div className="app-shell">
        <Sidebar />
        <main className="main-content">
          <header className="topbar">
            <div className="breadcrumb"><Link href="/">HealthCore Digital</Link><span aria-hidden="true">/</span><strong>Telemetry</strong></div>
          </header>
          <section className="welcome-section">
            <p className="eyebrow">Engineering operations</p>
            <h1>Telemetry report.</h1>
            <p className="welcome-copy">Technical volume, error, and latency metrics for the selected UTC period.</p>
          </section>

          <section className="panel">
            <form className="supplier-form" onSubmit={submitPeriod}>
              <label>Start (UTC)<input type="datetime-local" value={startDate} onChange={(event) => setStartDate(event.target.value)} required /></label>
              <label>End (UTC)<input type="datetime-local" value={endDate} onChange={(event) => setEndDate(event.target.value)} required /></label>
              <button className="button supplier-submit" type="submit" disabled={loading}>Apply period</button>
            </form>
          </section>

          {error && <section className="panel"><div className="inventory-error" role="alert">{error}</div></section>}
          {loading && <section className="panel"><p>Loading telemetry report...</p></section>}

          {report && !loading && (
            <>
              <section className="panel">
                <div className="panel-heading"><div><p className="eyebrow">Current period</p><h2>Report window</h2></div></div>
                <p><strong>From:</strong> {report.period.from}</p>
                <p><strong>To:</strong> {report.period.to}</p>
              </section>

              <section className="panel">
                <div className="panel-heading"><div><p className="eyebrow">Operational volume</p><h2>Events per day</h2></div></div>
                <div className="supplier-table-wrap"><table className="supplier-table"><thead><tr><th>Date</th><th>Event type</th><th>Count</th></tr></thead><tbody>
                  {report.metrics.events_per_day.map((row) => <tr key={`${row.date}-${row.event_type}`}><td>{row.date}</td><td><code>{row.event_type}</code></td><td>{row.event_count}</td></tr>)}
                </tbody></table></div>
              </section>

              <section className="panel">
                <div className="panel-heading"><div><p className="eyebrow">Reliability</p><h2>Error rate by type</h2></div></div>
                <div className="supplier-table-wrap"><table className="supplier-table"><thead><tr><th>Date</th><th>Event type</th><th>Total</th><th>Errors</th><th>Rate</th></tr></thead><tbody>
                  {report.metrics.error_rate_by_type.map((row) => <tr key={`${row.date}-${row.event_type}`}><td>{row.date}</td><td><code>{row.event_type}</code></td><td>{row.total_events}</td><td>{row.error_events}</td><td>{(row.error_rate * 100).toFixed(2)}%</td></tr>)}
                </tbody></table></div>
              </section>

              <section className="panel">
                <div className="panel-heading"><div><p className="eyebrow">Response time</p><h2>API latency</h2></div></div>
                <div className="supplier-table-wrap"><table className="supplier-table"><thead><tr><th>Date</th><th>Average ms</th><th>P95 ms</th></tr></thead><tbody>
                  {report.metrics.latency_by_day.map((row) => <tr key={row.date}><td>{row.date}</td><td>{row.average_ms}</td><td>{row.p95_ms}</td></tr>)}
                </tbody></table></div>
              </section>
            </>
          )}
        </main>
      </div>
    </AuthGate>
  );
}
