/**
 * Inventory API client module.
 *
 * All inventory API calls go through this module. No raw `fetch` calls
 * directly in inventory components.
 *
 * The API is accessed via the Next.js proxy (/inventory-api/) which
 * forwards to the Supplier Directory API's /inventory/ endpoints.
 * Write endpoints require a valid Bearer token from the auth system.
 */

import { getToken } from "@/lib/auth";
import type {
  InboundShipmentCreate,
  InboundShipmentResponse,
  MedicalSupply,
  MedicalSupplyListResponse,
  OrderDisplayRow,
  OrderListResponse,
  OutboundShipmentCreate,
  OutboundShipmentResponse,
} from "@/types/inventory";

/** Base URL for inventory API requests (uses Next.js proxy by default). */
const INVENTORY_BASE = (
  process.env.NEXT_PUBLIC_INVENTORY_API_URL || "/inventory-api"
).replace(/\/$/, "");

// ── Helpers ────────────────────────────────────────────────

class InventoryApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "InventoryApiError";
    this.status = status;
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (response.status === 401) {
    // Token expired or missing — existing auth guard will redirect
    throw new InventoryApiError("Authentication required. Please sign in again.", 401);
  }

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = body?.detail;

    // FastAPI validation error arrays
    const message = Array.isArray(detail)
      ? detail
          .map(
            (i: { loc?: unknown[]; msg?: string }) =>
              `${i.loc?.at(-1) ?? "Field"}: ${i.msg ?? "invalid"}`
          )
          .join("; ")
      : typeof detail === "string"
        ? detail
        : body?.message;

    throw new InventoryApiError(
      message || `Request failed (HTTP ${response.status})`,
      response.status
    );
  }

  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

async function authenticatedFetch(
  endpoint: string,
  options: RequestInit = {}
): Promise<Response> {
  const headers = new Headers(options.headers);
  headers.set("Content-Type", "application/json");
  const token = getToken();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 15000);
  try {
    return await fetch(`${INVENTORY_BASE}${endpoint}`, {
      ...options,
      headers,
      signal: controller.signal,
    });
  } finally {
    clearTimeout(timeoutId);
  }
}

// ── Public endpoints (no auth required) ─────────────────────

/**
 * Fetch all medical supplies (products) with computed stock.
 * Public endpoint — no auth required.
 */
export async function getProducts(): Promise<MedicalSupplyListResponse> {
  const response = await authenticatedFetch("/products");
  return handleResponse<MedicalSupplyListResponse>(response);
}

/**
 * Fetch a single medical supply by ID with computed stock.
 * Public endpoint — no auth required.
 */
export async function getProductById(id: number): Promise<MedicalSupply> {
  const response = await authenticatedFetch(`/products/${id}`);
  return handleResponse<MedicalSupply>(response);
}

/**
 * Fetch order history (both inbound and outbound).
 * Public endpoint — no auth required.
 */
export async function getOrders(): Promise<OrderListResponse> {
  const response = await authenticatedFetch("/orders");
  return handleResponse<OrderListResponse>(response);
}

// ── Protected endpoints (auth required) ────────────────────

/**
 * Record an inbound shipment (stock received from supplier).
 * Requires authentication.
 */
export async function createInboundOrder(
  payload: InboundShipmentCreate
): Promise<InboundShipmentResponse> {
  const response = await authenticatedFetch("/orders/inbound", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  return handleResponse<InboundShipmentResponse>(response);
}

/**
 * Record an outbound shipment (stock dispensed to clinic).
 * Requires authentication.
 * Returns HTTP 400 with a readable message if stock is insufficient.
 */
export async function createOutboundOrder(
  payload: OutboundShipmentCreate
): Promise<OutboundShipmentResponse> {
  const response = await authenticatedFetch("/orders/outbound", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  return handleResponse<OutboundShipmentResponse>(response);
}

// ── Normalisation helpers ──────────────────────────────────

/**
 * Normalise the order-list response into a flat, sorted display list.
 */
export function normalizeOrders(data: OrderListResponse): OrderDisplayRow[] {
  const rows: OrderDisplayRow[] = [
    ...data.inbound.map(
      (o): OrderDisplayRow => ({
        id: o.id,
        medical_supply_id: o.medical_supply_id,
        medical_supply_name: o.medical_supply_name,
        quantity: o.quantity,
        direction: "inbound",
        created_at: o.created_at,
        user_uuid: o.user_uuid,
        supplier_name: o.supplier_name,
        notes: o.notes,
      })
    ),
    ...data.outbound.map(
      (o): OrderDisplayRow => ({
        id: o.id,
        medical_supply_id: o.medical_supply_id,
        medical_supply_name: o.medical_supply_name,
        quantity: o.quantity,
        direction: "outbound",
        created_at: o.created_at,
        user_uuid: o.user_uuid,
        destination_clinic: o.destination_clinic,
        notes: o.notes,
      })
    ),
  ];

  // Sort by date descending, with id as tie-breaker
  rows.sort((a, b) => {
    const dateCmp = new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
    if (dateCmp !== 0) return dateCmp;
    return b.id - a.id;
  });

  return rows;
}

export { InventoryApiError };