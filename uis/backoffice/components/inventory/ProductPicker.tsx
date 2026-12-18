"use client";

import type { MedicalSupply } from "@/types/inventory";

interface ProductPickerProps {
  products: MedicalSupply[];
  selectedId: number | null;
  onChange: (id: number) => void;
  disabled?: boolean;
  error?: string;
}

/**
 * Reusable product picker displaying supply names, not raw IDs.
 */
export default function ProductPicker({
  products,
  selectedId,
  onChange,
  disabled = false,
  error,
}: ProductPickerProps) {
  return (
    <div>
      <label htmlFor="product-select" className="block text-sm font-medium mb-1">
        Medical Supply
      </label>
      <select
        id="product-select"
        value={selectedId ?? ""}
        onChange={(e) => onChange(Number(e.target.value))}
        disabled={disabled}
        className="w-full rounded-md border border-[var(--color-border)] bg-[var(--color-card)] px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] disabled:opacity-50"
      >
        <option value="">-- Select a supply --</option>
        {products.map((p) => (
          <option key={p.id} value={p.id}>
            {p.name} (SKU: {p.sku})
          </option>
        ))}
      </select>
      {error && (
        <p role="alert" className="mt-1 text-sm text-red-600">
          {error}
        </p>
      )}
    </div>
  );
}