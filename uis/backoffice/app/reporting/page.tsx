"use client";

import { useEffect, useState } from "react";

type Performance = {
  location_id: string;
  country: string;
  week_start: string;
  total_purchase_cost: number;
  total_waste_cost: number;
  waste_ratio: number;
  stockout_events_count: number;
  price_alert_events_count: number;
  currency: string;
};

export default function ReportingPage() {
  const [rows, setRows] = useState<Performance[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function load() {
      try {
        const token = localStorage.getItem("brasaland_token");
        const response = await fetch(
          "/api/reporting/weekly-location-performance",
          {
            headers: token
              ? { Authorization: `Bearer ${token}` }
              : {},
            cache: "no-store",
          }
        );

        if (response.status === 401) {
          window.location.replace("/login");
          return;
        }

        if (!response.ok) {
          throw new Error("No se pudieron cargar los KPIs.");
        }

        const data = await response.json();
        const records = Array.isArray(data)
          ? data
          : data.locations ?? data.rows ?? data.data;

        if (!Array.isArray(records)) {
          throw new Error("Formato de respuesta no reconocido.");
        }

        setRows(records.map((row: Performance) => ({ ...row, week_start: row.week_start ?? data.week_start })));
      } catch (err) {
        setError(
          err instanceof Error ? err.message : "Error de conexión."
        );
      } finally {
        setLoading(false);
      }
    }

    load();
  }, []);

  return (
    <main style={{ padding: 32 }}>
      <h1>Brasaland — Rendimiento semanal</h1>
      <p>Indicadores de negocio por local y país.</p>

      {loading && <p>Cargando indicadores...</p>}
      {error && <p role="alert">{error}</p>}

      {!loading && !error && rows.length === 0 && (
        <p>No hay datos disponibles para el período.</p>
      )}

      {rows.length > 0 && (
        <>
          <p>Semana de inicio: {rows[0].week_start}</p>

          <div style={{ overflowX: "auto" }}>
            <table style={{
              width: "100%",
              borderCollapse: "collapse",
              textAlign: "left"
            }}>
              <thead>
                <tr style={{ background: "#183b32", color: "white" }}>
                  {[
                    "Local",
                    "País",
                    "Semana",
                    "Total Purchase Cost",
                    "Total Waste Cost",
                    "Waste Ratio",
                    "Stockout Events Count",
                    "Price Alert Events Count"
                  ].map(label => (
                    <th key={label} style={{ padding: 14 }}>
                      {label}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map(row => (
                  <tr
                    key={`${row.location_id}-${row.week_start}`}
                    style={{ borderBottom: "1px solid #ddd" }}
                  >
                    <td style={{ padding: 12 }}>{row.location_id}</td>
                    <td>{row.country}</td>
                    <td>{row.week_start}</td>
                    <td>
                      {Number(row.total_purchase_cost).toFixed(2)}
                      {" "}{row.currency}
                    </td>
                    <td>
                      {Number(row.total_waste_cost).toFixed(2)}
                      {" "}{row.currency}
                    </td>
                    <td>{Number(row.waste_ratio).toFixed(4)}</td>
                    <td>{row.stockout_events_count}</td>
                    <td>{row.price_alert_events_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </main>
  );
}
