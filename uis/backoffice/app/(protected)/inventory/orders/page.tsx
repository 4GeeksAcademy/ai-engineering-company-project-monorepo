"use client";

import { useCallback, useEffect, useState } from "react";
import { getOrders, normalizeOrders } from "@/lib/inventory";
import type { OrderDisplayRow } from "@/types/inventory";
import AlertBanner from "@/components/inventory/AlertBanner";

type PageState = "loading" | "loaded" | "error";

export default function OrderHistoryPage() {
  const [rows, setRows] = useState<OrderDisplayRow[]>([]);
  const [state, setState] = useState<PageState>("loading");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setState("loading");
    setError("");
    try {
      const data = await getOrders();
      setRows(normalizeOrders(data));
      setState("loaded");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load order history.");
      setState("error");
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  // ── Helpers ────────────────────────────────────────────
  function formatDate(iso: string): string {
    const d = new Date(iso);
    return d.toLocaleDateString("en-US", {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  // ── Loading state ──────────────────────────────────────
  if (state === "loading") {
    return (
      <p className="py-12 text-center text-[var(--color-text-muted)]">
        Loading movement history…
      </p>
    );
  }

  // ── Error state ────────────────────────────────────────
  if (state === "error") {
    return (
      <div className="space-y-4">
        <AlertBanner type="error" message={error} />
        <button
          type="button"
          onClick={load}
          className="rounded-md bg-[var(--color-primary)] px-4 py-2 text-sm text-white hover:opacity-90"
        >
          Retry
        </button>
      </div>
    );
  }

  // ── Empty state ────────────────────────────────────────
  if (rows.length === 0) {
    return (
      <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-8 text-center shadow-sm">
        <p className="text-[var(--color-text-muted)]">
          No movement history yet. Record a delivery or consumption to get started.
        </p>
      </div>
    );
  }

  // ── History table ──────────────────────────────────────
  return (
    <div className="space-y-4">
      <p className="text-sm text-[var(--color-text-muted)]">
        Showing {rows.length} movement record(s), most recent first.
      </p>

      <div className="overflow-x-auto rounded-xl border border-[var(--color-border)] shadow-sm">
        <table className="w-full text-sm">
          <thead className="bg-[var(--color-bg)] text-left">
            <tr>
              <th className="px-4 py-3 font-semibold">Supply</th>
              <th className="px-4 py-3 font-semibold">Quantity</th>
              <th className="px-4 py-3 font-semibold">Direction</th>
              <th className="px-4 py-3 font-semibold">Date</th>
              <th className="px-4 py-3 font-semibold">Details</th>
              <th className="px-4 py-3 font-semibold">Recorded by</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--color-border)]">
            {rows.map((row) => (
              <tr key={`${row.direction}-${row.id}`} className="bg-[var(--color-card)] hover:bg-[var(--color-bg)] transition">
                <td className="px-4 py-3 font-medium">{row.medical_supply_name}</td>
                <td className="px-4 py-3">{row.quantity}</td>
                <td className="px-4 py-3">
                  {row.direction === "inbound" ? (
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700">
                      <span className="inline-block h-1.5 w-1.5 rounded-full bg-emerald-500" aria-hidden="true" />
                      Inbound
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded-full bg-orange-50 px-2.5 py-0.5 text-xs font-medium text-orange-700">
                      <span className="inline-block h-1.5 w-1.5 rounded-full bg-orange-500" aria-hidden="true" />
                      Outbound
                    </span>
                  )}
                </td>
                <td className="px-4 py-3 text-[var(--color-text-muted)]">{formatDate(row.created_at)}</td>
                <td className="px-4 py-3 text-[var(--color-text-muted)] max-w-[200px] truncate" title={row.supplier_name || row.destination_clinic || row.notes || ""}>
                  {row.direction === "inbound"
                    ? row.supplier_name
                      ? `From: ${row.supplier_name}`
                      : ""
                    : row.destination_clinic
                      ? `To: ${row.destination_clinic}`
                      : ""}
                  {row.notes && <span className="block text-xs opacity-70">{row.notes}</span>}
                </td>
                <td className="px-4 py-3 font-mono text-xs text-[var(--color-text-muted)]">
                  {row.user_uuid ? row.user_uuid.substring(0, 8) + "…" : "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}