import { authFetch, readApiResponse } from "@/lib/auth";
import { track } from "@/lib/telemetry";

export type InventoryProduct = {
  id: number;
  name: string;
  sku: string;
  category: "ppe" | "wound_care" | "diagnostics" | "medications" | "consumables";
  unit: "box" | "unit" | "pack" | "vial";
  country: "US" | "UK";
  expiry_date?: string | null;
  current_stock: number;
};

export type InventoryOrder = {
  order_type: "inbound" | "outbound";
  order_id: number;
  supply: InventoryProduct;
  quantity: number;
  clinic_id: number;
  created_at: string;
  user_uuid: string;
  vendor_name?: string | null;
  consumption_type?: "clinical_use" | "expiry_waste" | null;
};

export type InventoryProductCreate = Omit<InventoryProduct, "id" | "current_stock">;

export type InventoryInboundCreate = {
  supply_id: number;
  quantity: number;
  vendor_name: string;
  clinic_id: number;
  total_cost: number;
};

export type InventoryOutboundCreate = {
  supply_id: number;
  quantity: number;
  consumption_type: "clinical_use" | "expiry_waste";
  clinic_id: number;
};

const inventoryLoadError = "Unable to load inventory. Check your connection and try again.";
const historyLoadError = "Unable to load inventory history. Check your connection and try again.";

function telemetryProductCategory(category: InventoryProduct["category"]): "medication" | "ppe" | "consumable" | "equipment" {
  if (category === "ppe") return "ppe";
  if (category === "medications") return "medication";
  if (category === "diagnostics") return "equipment";
  return "consumable";
}

async function inventoryRequest<T>(path: string, fallback: string, options?: RequestInit): Promise<T> {
  const response = await authFetch(path, options);
  return readApiResponse<T>(response, fallback);
}

export async function getInventoryProducts(): Promise<InventoryProduct[]> {
  const products = await inventoryRequest<InventoryProduct[]>("/inventory/products", inventoryLoadError);
  const threshold = lowStockThreshold(products);
  for (const product of products) {
    if (product.expiry_date) {
      const expiry = new Date(`${product.expiry_date}T00:00:00Z`);
      const daysRemaining = Math.ceil((expiry.getTime() - Date.now()) / 86400000);
      if (daysRemaining >= 0 && daysRemaining <= 30 && product.current_stock > 0) {
        track("supply_expiry_flagged", {
          clinic_id: "clinic-unassigned",
          country: product.country,
          product_id: String(product.id),
          product_category: telemetryProductCategory(product.category),
          quantity: product.current_stock,
          expiry_date: product.expiry_date,
          department: "general_consultation",
        });
      }
    }
    if (threshold > 0 && product.current_stock <= threshold) {
      track("stock_threshold_triggered", {
        clinic_id: "clinic-unassigned",
        country: product.country,
        product_id: String(product.id),
        product_category: telemetryProductCategory(product.category),
        quantity: product.current_stock,
        threshold,
        department: "general_consultation",
      });
    }
  }
  return products;
}

export function getInventoryProduct(supplyId: number): Promise<InventoryProduct> {
  return inventoryRequest(
    `/inventory/products/${supplyId}`,
    "Unable to refresh this supply's available stock. Try again.",
  );
}

export function getInventoryOrders(): Promise<InventoryOrder[]> {
  return inventoryRequest("/inventory/orders", historyLoadError);
}

export function createInventoryProduct(payload: InventoryProductCreate): Promise<InventoryProduct> {
  return inventoryRequest("/inventory/products", "Unable to register the supply. Check the details and try again.", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function createInventoryInboundOrder(payload: InventoryInboundCreate): Promise<unknown> {
  const inventoryPayload = {
    supply_id: payload.supply_id,
    quantity: payload.quantity,
    vendor_name: payload.vendor_name,
    clinic_id: payload.clinic_id,
  };
  const order = await inventoryRequest<{ id: number }>("/inventory/orders/inbound", "Unable to record the delivery. Check the details and try again.", {
    method: "POST",
    body: JSON.stringify(inventoryPayload),
  });
  try {
    const product = await getInventoryProduct(payload.supply_id);
    track("inbound_order_created", {
      clinic_id: String(payload.clinic_id),
      country: product.country,
      product_id: String(payload.supply_id),
      product_category: telemetryProductCategory(product.category),
      quantity: payload.quantity,
      order_id: String(order.id),
      vendor_id: "vendor-unidentified",
      total_cost: payload.total_cost,
    });
  } catch {
    track("api_request_failed", {
      route_category: "inventory",
      status_code: 500,
      error_code: "server_error",
    });
  }
  return order;
}

export async function createInventoryOutboundOrder(payload: InventoryOutboundCreate): Promise<unknown> {
  const order = await inventoryRequest<{ id: number }>("/inventory/orders/outbound", "Unable to record the consumption. Check the details and try again.", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  try {
    const product = await getInventoryProduct(payload.supply_id);
    track("outbound_order_created", {
      clinic_id: String(payload.clinic_id),
      country: product.country,
      product_id: String(payload.supply_id),
      product_category: telemetryProductCategory(product.category),
      quantity: payload.quantity,
      department: "general_consultation",
      order_id: String(order.id),
    });
  } catch {
    track("api_request_failed", {
      route_category: "inventory",
      status_code: 500,
      error_code: "server_error",
    });
  }
  return order;
}

export function lowStockThreshold(products: InventoryProduct[]): number {
  // The Phase 6 contract has no per-product reorder point. Use a consistent UI
  // advisory derived from returned available stock, never a company policy.
  const positiveStocks = products.map(({ current_stock }) => current_stock).filter((stock) => stock > 0).sort((a, b) => a - b);
  if (!positiveStocks.length) return 0;
  return Math.max(1, Math.ceil(positiveStocks[Math.floor(positiveStocks.length / 2)] * 0.25));
}

export function formatInventoryDate(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Date unavailable";
  return new Intl.DateTimeFormat("en", { dateStyle: "medium", timeStyle: "short" }).format(date);
}
