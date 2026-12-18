"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { getProducts } from "@/lib/inventory";
import type { MedicalSupply } from "@/types/inventory";
import StockIndicator from "@/components/inventory/StockIndicator";
import AlertBanner from "@/components/inventory/AlertBanner";

type PageState = "loading" | "loaded" | "error";

export default function InventoryProductsPage() {
  const [products, setProducts] = useState<MedicalSupply[]>([]);
  const [state, setState] = useState<PageState>("loading");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setState("loading");
    setError("");
    try {
      const data = await getProducts();
      setProducts(data.items || []);
      setState("loaded");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load medical supplies.");
      setState("error");
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  // ── Loading state ──────────────────────────────────────
  if (state === "loading") {
    return (
      <p className="py-12 text-center text-[var(--color-text-muted)]">
        Loading medical supplies…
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
  if (products.length === 0) {
    return (
      <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-8 text-center shadow-sm">
        <p className="text-[var(--color-text-muted)]">
          No medical supplies found. Seed the inventory database to get started.
        </p>
      </div>
    );
  }

  // ── Product table ─────────────────────────────────────
  return (
    <div className="space-y-4">
      <AlertBanner type="info" message={`Showing ${products.length} medical supply item(s).`} />

      <div className="overflow-x-auto rounded-xl border border-[var(--color-border)] shadow-sm">
        <table className="w-full text-sm">
          <thead className="bg-[var(--color-bg)] text-left">
            <tr>
              <th className="px-4 py-3 font-semibold">Supply Name</th>
              <th className="px-4 py-3 font-semibold">SKU</th>
              <th className="px-4 py-3 font-semibold">Category</th>
              <th className="px-4 py-3 font-semibold">Unit</th>
              <th className="px-4 py-3 font-semibold">Stock</th>
              <th className="px-4 py-3 font-semibold">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--color-border)]">
            {products.map((p) => (
              <tr key={p.id} className="bg-[var(--color-card)] hover:bg-[var(--color-bg)] transition">
                <td className="px-4 py-3 font-medium">{p.name}</td>
                <td className="px-4 py-3 text-[var(--color-text-muted)]">{p.sku}</td>
                <td className="px-4 py-3">
                  <span className="rounded-full bg-[var(--color-bg)] px-2.5 py-0.5 text-xs font-medium capitalize">
                    {p.category}
                  </span>
                </td>
                <td className="px-4 py-3 text-[var(--color-text-muted)]">{p.unit}</td>
                <td className="px-4 py-3">
                  <StockIndicator currentStock={p.current_stock} unit={p.unit} />
                </td>
                <td className="px-4 py-3">
                  <div className="flex gap-2">
                    <Link
                      href={`/inventory/orders/inbound?supplyId=${p.id}`}
                      className="rounded-md bg-[var(--color-primary)] px-3 py-1.5 text-xs font-medium text-white no-underline hover:opacity-90"
                    >
                      Receive delivery
                    </Link>
                    <Link
                      href={`/inventory/orders/outbound?supplyId=${p.id}`}
                      className="rounded-md border border-[var(--color-border)] px-3 py-1.5 text-xs font-medium no-underline hover:bg-[var(--color-bg)]"
                    >
                      Record consumption
                    </Link>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}