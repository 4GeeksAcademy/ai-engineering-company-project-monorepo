"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import { getProducts, getProductById, createOutboundOrder } from "@/lib/inventory";
import type { MedicalSupply } from "@/types/inventory";
import ProductPicker from "@/components/inventory/ProductPicker";
import StockIndicator from "@/components/inventory/StockIndicator";
import AlertBanner from "@/components/inventory/AlertBanner";
import { InlineError } from "@/components/inventory/AlertBanner";

type FormState = "idle" | "submitting" | "success" | "error";

const HEALTHCORE_CLINICS = [
  "HealthCore Austin Central",
  "HealthCore Austin North",
  "HealthCore San Antonio",
  "HealthCore Miami",
  "HealthCore Orlando",
  "HealthCore Atlanta",
  "HealthCore Austin Central (UK)",
  "HealthCore London",
  "HealthCore Manchester",
];

export default function OutboundConsumptionPage() {
  const searchParams = useSearchParams();
  const preselectedId = searchParams.get("supplyId")
    ? Number(searchParams.get("supplyId"))
    : null;

  const [products, setProducts] = useState<MedicalSupply[]>([]);
  const [productsLoaded, setProductsLoaded] = useState(false);
  const [productsError, setProductsError] = useState("");

  const [selectedSupplyId, setSelectedSupplyId] = useState<number | null>(preselectedId);
  const [selectedSupply, setSelectedSupply] = useState<MedicalSupply | null>(null);
  const [stockLoading, setStockLoading] = useState(false);

  const [quantity, setQuantity] = useState("");
  const [destinationClinic, setDestinationClinic] = useState("");
  const [notes, setNotes] = useState("");

  const [formState, setFormState] = useState<FormState>("idle");
  const [formError, setFormError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");

  // Track the latest request to avoid stale results when selections change quickly
  const latestRequestId = useRef(0);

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

  // ── Fetch live stock when supply selection changes ─────
  useEffect(() => {
    if (selectedSupplyId === null) {
      setSelectedSupply(null);
      return;
    }

    const requestId = ++latestRequestId.current;
    setStockLoading(true);

    getProductById(selectedSupplyId)
      .then((supply) => {
        // Only update if this is still the latest request
        if (requestId === latestRequestId.current) {
          setSelectedSupply(supply);
          setStockLoading(false);
        }
      })
      .catch(() => {
        if (requestId === latestRequestId.current) {
          setSelectedSupply(null);
          setStockLoading(false);
        }
      });
  }, [selectedSupplyId]);

  // ── Validation ─────────────────────────────────────────
  const quantityNum = parseInt(quantity, 10);
  const isValidQuantity = !isNaN(quantityNum) && quantityNum > 0 && Number.isInteger(quantityNum);
  const currentStock = selectedSupply?.current_stock ?? 0;
  const exceedsStock = isValidQuantity && selectedSupply !== null && quantityNum > currentStock;

  const canSubmit =
    formState !== "submitting" &&
    selectedSupplyId !== null &&
    isValidQuantity &&
    !exceedsStock &&
    destinationClinic.trim() !== "" &&
    !stockLoading;

  // ── Submit handler ─────────────────────────────────────
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!canSubmit) return;

    setFormError("");
    setSuccessMessage("");
    setFormState("submitting");

    try {
      const result = await createOutboundOrder({
        medical_supply_id: selectedSupplyId!,
        quantity: quantityNum,
        destination_clinic: destinationClinic,
        notes,
      });

      setSuccessMessage(
        `Consumption recorded successfully! ${quantityNum} unit(s) of "${result.medical_supply_name}" dispatched to ${result.destination_clinic}.`
      );
      setFormState("success");

      // Reset form
      setSelectedSupplyId(preselectedId);
      setQuantity("");
      setDestinationClinic("");
      setNotes("");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to record consumption.";
      setFormError(msg);
      setFormState("error");
    }
  };

  // ── Compute inline stock warning ───────────────────────
  const stockWarning =
    exceedsStock && selectedSupply
      ? `Requested ${quantityNum} unit(s), but only ${currentStock} available.`
      : "";

  // ── Loading state ──────────────────────────────────────
  if (!productsLoaded) {
    return (
      <p className="py-12 text-center text-[var(--color-text-muted)]">
        Loading supplies…
      </p>
    );
  }

  if (productsError) {
    return <AlertBanner type="error" message={productsError} />;
  }

  // ── Form ───────────────────────────────────────────────
  return (
    <div className="mx-auto max-w-lg">
      <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm">
        <h2 className="text-lg font-semibold mb-4">Record Consumption</h2>
        <p className="text-sm text-[var(--color-text-muted)] mb-6">
          Record stock dispensed to a clinic.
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
            onChange={(id) => {
              setSelectedSupplyId(id);
              // Clear quantity-related warnings when supply changes
              setQuantity("");
            }}
            disabled={formState === "submitting"}
          />

          {/* Current stock display */}
          {selectedSupplyId !== null && (
            <div className="rounded-md bg-[var(--color-bg)] border border-[var(--color-border)] px-4 py-3">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium">Available Stock:</span>
                {stockLoading ? (
                  <span className="text-sm text-[var(--color-text-muted)]">Refreshing…</span>
                ) : selectedSupply ? (
                  <StockIndicator currentStock={currentStock} unit={selectedSupply.unit} />
                ) : (
                  <span className="text-sm text-red-600">Unable to load stock</span>
                )}
              </div>
            </div>
          )}

          {/* Quantity */}
          <div>
            <label htmlFor="outbound-quantity" className="block text-sm font-medium mb-1">
              Quantity
            </label>
            <input
              id="outbound-quantity"
              type="number"
              min="1"
              step="1"
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
              disabled={formState === "submitting" || stockLoading}
              required
              placeholder="Positive whole number"
              className={`w-full rounded-md border px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] disabled:opacity-50 ${
                stockWarning
                  ? "border-red-500 bg-red-50"
                  : "border-[var(--color-border)] bg-[var(--color-card)]"
              }`}
            />
            {/* Inline oversell warning */}
            {stockWarning && <InlineError message={stockWarning} />}
            {quantity && !isValidQuantity && !stockWarning && (
              <InlineError message="Quantity must be a positive whole number." />
            )}
            {/* Show backend error near quantity if it's about stock */}
            {formState === "error" && formError.toLowerCase().includes("stock") && (
              <InlineError message={formError} />
            )}
          </div>

          {/* Destination clinic */}
          <div>
            <label htmlFor="outbound-clinic" className="block text-sm font-medium mb-1">
              Destination Clinic
            </label>
            <select
              id="outbound-clinic"
              value={destinationClinic}
              onChange={(e) => setDestinationClinic(e.target.value)}
              disabled={formState === "submitting"}
              required
              className="w-full rounded-md border border-[var(--color-border)] bg-[var(--color-card)] px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] disabled:opacity-50"
            >
              <option value="">-- Select a clinic --</option>
              {HEALTHCORE_CLINICS.map((clinic) => (
                <option key={clinic} value={clinic}>
                  {clinic}
                </option>
              ))}
            </select>
          </div>

          {/* Notes */}
          <div>
            <label htmlFor="outbound-notes" className="block text-sm font-medium mb-1">
              Notes <span className="text-[var(--color-text-muted)]">(optional)</span>
            </label>
            <textarea
              id="outbound-notes"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              disabled={formState === "submitting"}
              rows={3}
              placeholder="e.g. clinical_use, expiry_waste"
              className="w-full rounded-md border border-[var(--color-border)] bg-[var(--color-card)] px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] disabled:opacity-50"
            />
          </div>

          {/* Actions */}
          <div className="flex gap-3 pt-2">
            <button
              type="submit"
              disabled={!canSubmit}
              className={`rounded-md px-5 py-2 text-sm font-medium text-white hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50 ${
                stockWarning
                  ? "bg-red-600 hover:bg-red-700"
                  : "bg-[var(--color-primary)]"
              }`}
            >
              {formState === "submitting"
                ? "Recording consumption…"
                : stockWarning
                  ? "Insufficient Stock"
                  : "Record Consumption"}
            </button>
            <button
              type="button"
              onClick={() => {
                setSelectedSupplyId(preselectedId);
                setQuantity("");
                setDestinationClinic("");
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