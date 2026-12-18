"use client";

import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { getProducts, createInboundOrder } from "@/lib/inventory";
import type { MedicalSupply } from "@/types/inventory";
import ProductPicker from "@/components/inventory/ProductPicker";
import AlertBanner from "@/components/inventory/AlertBanner";

type FormState = "idle" | "submitting" | "success" | "error";

export default function InboundDeliveryPage() {
  const searchParams = useSearchParams();
  const preselectedId = searchParams.get("supplyId")
    ? Number(searchParams.get("supplyId"))
    : null;

  const [products, setProducts] = useState<MedicalSupply[]>([]);
  const [productsLoaded, setProductsLoaded] = useState(false);
  const [productsError, setProductsError] = useState("");

  const [selectedSupplyId, setSelectedSupplyId] = useState<number | null>(preselectedId);
  const [quantity, setQuantity] = useState("");
  const [supplierName, setSupplierName] = useState("");
  const [notes, setNotes] = useState("");

  const [formState, setFormState] = useState<FormState>("idle");
  const [formError, setFormError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");

  // ── Load products on mount ─────────────────────────────
  const loadProducts = useCallback(async () => {
    try {
      const data = await getProducts();
      setProducts(data.items || []);
      setProductsLoaded(true);
    } catch (err) {
      setProductsError(err instanceof Error ? err.message : "Failed to load supplies.");
    }
  }, []);

  useEffect(() => {
    void loadProducts();
  }, [loadProducts]);

  // ── Validation ─────────────────────────────────────────
  const quantityNum = parseInt(quantity, 10);
  const isValidQuantity = !isNaN(quantityNum) && quantityNum > 0 && Number.isInteger(quantityNum);
  const canSubmit = formState !== "submitting" && selectedSupplyId !== null && isValidQuantity;

  // ── Submit handler ─────────────────────────────────────
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!canSubmit) return;

    setFormError("");
    setSuccessMessage("");
    setFormState("submitting");

    try {
      const result = await createInboundOrder({
        medical_supply_id: selectedSupplyId!,
        quantity: quantityNum,
        supplier_name: supplierName,
        notes,
      });

      setSuccessMessage(
        `Delivery received successfully! ${quantityNum} unit(s) of "${result.medical_supply_name}" added to stock.`
      );
      setFormState("success");

      // Reset form
      setSelectedSupplyId(preselectedId);
      setQuantity("");
      setSupplierName("");
      setNotes("");
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Failed to record delivery.");
      setFormState("error");
    }
  };

  // ── Loading state ──────────────────────────────────────
  if (!productsLoaded) {
    return (
      <p className="py-12 text-center text-[var(--color-text-muted)]">
        Loading supplies…
      </p>
    );
  }

  // ── Error loading products ─────────────────────────────
  if (productsError) {
    return <AlertBanner type="error" message={productsError} />;
  }

  // ── Form ───────────────────────────────────────────────
  return (
    <div className="mx-auto max-w-lg">
      <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm">
        <h2 className="text-lg font-semibold mb-4">Receive Delivery</h2>
        <p className="text-sm text-[var(--color-text-muted)] mb-6">
          Record stock received from a supplier.
        </p>

        {successMessage && (
          <div className="mb-4">
            <AlertBanner
              type="success"
              message={successMessage}
              onDismiss={() => setSuccessMessage("")}
            />
          </div>
        )}

        {formError && (
          <div className="mb-4">
            <AlertBanner
              type="error"
              message={formError}
              onDismiss={() => setFormError("")}
            />
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          {/* Product picker */}
          <ProductPicker
            products={products}
            selectedId={selectedSupplyId}
            onChange={(id) => setSelectedSupplyId(id)}
            disabled={formState === "submitting"}
          />

          {/* Quantity */}
          <div>
            <label htmlFor="inbound-quantity" className="block text-sm font-medium mb-1">
              Quantity
            </label>
            <input
              id="inbound-quantity"
              type="number"
              min="1"
              step="1"
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
              disabled={formState === "submitting"}
              required
              placeholder="Positive whole number"
              className="w-full rounded-md border border-[var(--color-border)] bg-[var(--color-card)] px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] disabled:opacity-50"
            />
            {quantity && !isValidQuantity && (
              <p role="alert" className="mt-1 text-sm text-red-600">
                Quantity must be a positive whole number.
              </p>
            )}
          </div>

          {/* Supplier name */}
          <div>
            <label htmlFor="inbound-supplier" className="block text-sm font-medium mb-1">
              Supplier Name <span className="text-[var(--color-text-muted)]">(optional)</span>
            </label>
            <input
              id="inbound-supplier"
              type="text"
              value={supplierName}
              onChange={(e) => setSupplierName(e.target.value)}
              disabled={formState === "submitting"}
              placeholder="e.g. McKesson Medical Supplies"
              className="w-full rounded-md border border-[var(--color-border)] bg-[var(--color-card)] px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] disabled:opacity-50"
            />
          </div>

          {/* Notes */}
          <div>
            <label htmlFor="inbound-notes" className="block text-sm font-medium mb-1">
              Notes <span className="text-[var(--color-text-muted)]">(optional)</span>
            </label>
            <textarea
              id="inbound-notes"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              disabled={formState === "submitting"}
              rows={3}
              placeholder="Any additional information…"
              className="w-full rounded-md border border-[var(--color-border)] bg-[var(--color-card)] px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] disabled:opacity-50"
            />
          </div>

          {/* Actions */}
          <div className="flex gap-3 pt-2">
            <button
              type="submit"
              disabled={!canSubmit}
              className="rounded-md bg-[var(--color-primary)] px-5 py-2 text-sm font-medium text-white hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {formState === "submitting" ? "Recording delivery…" : "Record Delivery"}
            </button>
            <button
              type="button"
              onClick={() => {
                setSelectedSupplyId(preselectedId);
                setQuantity("");
                setSupplierName("");
                setNotes("");
                setFormError("");
                setSuccessMessage("");
                setFormState("idle");
              }}
              disabled={formState === "submitting"}
              className="rounded-md border border-[var(--color-border)] px-5 py-2 text-sm font-medium hover:bg-[var(--color-bg)]"
            >
              Reset
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}