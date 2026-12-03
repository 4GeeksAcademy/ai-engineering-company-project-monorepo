"use client";

import { useMemo, type CSSProperties } from "react";
import {
  BRANCHES, CATEGORIES, ORIGINS, STATUSES,
  type IncidentBranch, type IncidentCategory, type IncidentOrigin,
  type IncidentStatus, type IncidentSummary,
} from "./types";

const panelStyle: CSSProperties = {
  background: "white",
  padding: 22,
  borderRadius: 14,
  border: "1px solid #e5dcd5",
  marginBottom: 24,
};

export default function IncidentMetrics({ summary }: { summary: IncidentSummary }) {
  const metricGroups = useMemo(() => [
    {
      title: "Por estado",
      items: Object.entries(STATUSES).map(([key, label]) => ({
        label, count: summary.by_status[key as IncidentStatus] ?? 0,
      })),
    },
    {
      title: "Por categoría",
      items: Object.entries(CATEGORIES).map(([key, label]) => ({
        label, count: summary.by_category[key as IncidentCategory] ?? 0,
      })),
    },
    {
      title: "Por origen",
      items: Object.entries(ORIGINS).map(([key, label]) => ({
        label, count: summary.by_origin[key as IncidentOrigin] ?? 0,
      })),
    },
    {
      title: "Por sede",
      items: Object.entries(BRANCHES).map(([key, label]) => ({
        label, count: summary.by_branch[key as IncidentBranch] ?? 0,
      })),
    },
  ], [summary]);

  return (
    <>
      <h2 style={{ fontSize: 32 }}>{summary.total} incidencias registradas</h2>
      <div style={{
        display: "grid",
        gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))",
        gap: 16,
      }}>
        {metricGroups.map((group) => (
          <div key={group.title} style={panelStyle}>
            <h3>{group.title}</h3>
            {group.items.map((item) => (
              <div key={item.label} style={{
                display: "flex", justifyContent: "space-between", gap: 12,
                padding: "5px 0", borderBottom: "1px solid #eee",
              }}>
                <span>{item.label}</span>
                <strong>{item.count}</strong>
              </div>
            ))}
          </div>
        ))}
      </div>
    </>
  );
}