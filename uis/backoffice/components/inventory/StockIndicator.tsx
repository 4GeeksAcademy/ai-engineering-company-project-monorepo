"use client";

/**
 * Stock indicator with visual and text labels.
 *
 * Suggested thresholds (UX defaults, not backend business rules):
 *   0     = Out of stock
 *   1–5   = Critical
 *   6–20  = Low
 *   21+   = Healthy
 */

interface StockIndicatorProps {
  currentStock: number;
  unit?: string;
}

export default function StockIndicator({ currentStock, unit = "unit" }: StockIndicatorProps) {
  const { color, bg, label } = getStockLevel(currentStock);

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ${bg} ${color}`}
    >
      <span
        className={`inline-block h-2 w-2 rounded-full ${color.replace("text-", "bg-")}`}
        aria-hidden="true"
      />
      {currentStock} {unit}
      <span className="sr-only">Stock level: {label}</span>
    </span>
  );
}

export function getStockLevel(currentStock: number): {
  color: string;
  bg: string;
  label: string;
} {
  if (currentStock <= 0) {
    return { color: "text-red-700", bg: "bg-red-50", label: "Out of stock" };
  }
  if (currentStock <= 5) {
    return { color: "text-orange-700", bg: "bg-orange-50", label: "Critical" };
  }
  if (currentStock <= 20) {
    return { color: "text-amber-700", bg: "bg-amber-50", label: "Low" };
  }
  return { color: "text-emerald-700", bg: "bg-emerald-50", label: "Healthy" };
}

/** Describe the stock level as a human-readable string. */
export function stockLevelLabel(currentStock: number): string {
  if (currentStock <= 0) return "Out of stock";
  if (currentStock <= 5) return "Critical";
  if (currentStock <= 20) return "Low";
  return "Healthy";
}