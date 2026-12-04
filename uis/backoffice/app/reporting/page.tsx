"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { Sidebar } from "@/components/sidebar";
import { ApiRequestError } from "@/lib/auth";
import { getMonthlyClinicSupplyReport, MonthlyClinicSupplyReport } from "@/lib/reporting";
import "../operations.css";

function formatMonth(value: string): string {
  const date = new Date(`${value}T00:00:00Z`);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat("en", { month: "long", year: "numeric", timeZone: "UTC" }).format(date);
}

export default function ReportingPage() {
  const [report, setReport] = useState<MonthlyClinicSupplyReport | null>(null);
  const [monthStart, setMonthStart] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadReport = useCallback(async (requestedMonth = "") => {
    setLoading(true);
    setError("");
    try {
      setReport(await getMonthlyClinicSupplyReport(requestedMonth || undefined));
    } catch (cause) {
      setError(cause instanceof ApiRequestError ? cause.message : "Unable to load monthly supply reporting. Check your connection and try again.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => void loadReport(), 0);
    return () => window.clearTimeout(timer);
  }, [loadReport]);

  const totals = useMemo(() => {
    if (!report) return { costUsd: 0, costGbp: 0, consumption: 0, stockouts: 0, expiry: 0 };
    return report.clinics.reduce((sum, clinic) => ({
      costUsd: sum.costUsd + (clinic.currency === "USD" ? clinic.total_supply_cost : 0),
      costGbp: sum.costGbp + (clinic.currency === "GBP" ? clinic.total_supply_cost : 0),
      consumption: sum.consumption + clinic.supply_consumption_count,
      stockouts: sum.stockouts + clinic.critical_stockout_count,
      expiry: sum.expiry + clinic.expiry_risk_count,
    }), { costUsd: 0, costGbp: 0, consumption: 0, stockouts: 0, expiry: 0 });
  }, [report]);

  return (
    <div className="workspace-shell">
      <Sidebar />
      <main className="workspace-main">
        <header className="operations-header">
          <div>
            <p className="operations-kicker">Operations reporting</p>
            <h1>Monthly Clinic Supply Performance</h1>
          </div>
          <form className="operations-filter" onSubmit={(event) => { event.preventDefault(); void loadReport(monthStart); }}>
            <label htmlFor="report-month">Reporting month</label>
            <input id="report-month" type="month" value={monthStart.slice(0, 7)} onChange={(event) => setMonthStart(event.target.value ? `${event.target.value}-01` : "")} />
            <button type="submit">View month</button>
          </form>
        </header>

        {loading && <p className="operations-loading">Loading monthly supply reporting...</p>}
        {error && <p className="operations-error" role="alert">{error}</p>}

        {report && !loading && (
          <>
            <p className="operations-period">Reporting period: {formatMonth(report.month_start)}</p>
            <section className="operations-kpi-grid" aria-label="Monthly supply KPIs">
              <article className="operations-kpi-card"><span>Total supply cost</span><strong>USD {totals.costUsd.toLocaleString()}</strong><strong>GBP {totals.costGbp.toLocaleString()}</strong><small>Costs remain in clinic country currency</small></article>
              <article className="operations-kpi-card"><span>Supply consumption count</span><strong>{totals.consumption}</strong><small>Outbound supply events</small></article>
              <article className="operations-kpi-card"><span>Critical stockout count</span><strong>{totals.stockouts}</strong><small>Threshold-triggered events</small></article>
              <article className="operations-kpi-card"><span>Expiry risk count</span><strong>{totals.expiry}</strong><small>Expiry-risk batches</small></article>
            </section>

            <section className="operations-table-section">
              <h2>Clinic detail</h2>
              {report.clinics.length === 0 ? (
                <p>No monthly clinic supply results are available for this period.</p>
              ) : (
                <div className="operations-table-wrap">
                  <table className="operations-table">
                    <thead><tr><th>Clinic</th><th>Country</th><th>Total supply cost</th><th>Supply consumption count</th><th>Critical stockout count</th><th>Expiry risk count</th></tr></thead>
                    <tbody>{report.clinics.map((clinic) => (
                      <tr key={clinic.clinic_id}><td>{clinic.clinic_id}</td><td>{clinic.country}</td><td>{clinic.total_supply_cost.toLocaleString()} {clinic.currency}</td><td>{clinic.supply_consumption_count}</td><td>{clinic.critical_stockout_count}</td><td>{clinic.expiry_risk_count}</td></tr>
                    ))}</tbody>
                  </table>
                </div>
              )}
            </section>
          </>
        )}
      </main>
    </div>
  );
}
