/**
 * TypeScript API contracts for the HealthCore Inventory Management module.
 *
 * These types mirror the FastAPI Pydantic schemas in
 * services/supplier-directory-api/src/inventory/schemas.py.
 */

// ── MedicalSupply (product-equivalent) ──────────────────────

export interface MedicalSupply {
  id: number;
  name: string;
  sku: string;
  description: string;
  category: string;
  unit: string;
  warehouse: string;
  unit_price: number;
  is_active: boolean;
  current_stock: number;
  created_at: string;
  updated_at: string;
}

export interface MedicalSupplyListResponse {
  items: MedicalSupply[];
  total: number;
}

// ── InboundShipment ─────────────────────────────────────────

export interface InboundShipmentCreate {
  medical_supply_id: number;
  quantity: number;
  supplier_name?: string;
  notes?: string;
}

export interface InboundShipmentResponse {
  id: number;
  medical_supply_id: number;
  quantity: number;
  created_at: string;
  user_uuid: string;
  supplier_name: string;
  notes: string;
  medical_supply_name: string;
}

// ── OutboundShipment ────────────────────────────────────────

export interface OutboundShipmentCreate {
  medical_supply_id: number;
  quantity: number;
  destination_clinic?: string;
  notes?: string;
}

export interface OutboundShipmentResponse {
  id: number;
  medical_supply_id: number;
  quantity: number;
  created_at: string;
  user_uuid: string;
  destination_clinic: string;
  notes: string;
  medical_supply_name: string;
}

// ── Order list response ─────────────────────────────────────

export interface OrderListResponse {
  inbound: InboundShipmentResponse[];
  outbound: OutboundShipmentResponse[];
  total: number;
}

// ── Combined display row for order history ──────────────────

export type MovementDirection = "inbound" | "outbound";

export interface OrderDisplayRow {
  id: number;
  medical_supply_id: number;
  medical_supply_name: string;
  quantity: number;
  direction: MovementDirection;
  created_at: string;
  user_uuid: string;
  /** Populated for inbound shipments */
  supplier_name?: string;
  /** Populated for outbound shipments */
  destination_clinic?: string;
  notes?: string;
}