export type Country = 'Colombia' | 'USA';

export type Category =
  | 'carne'
  | 'verduras_y_hortalizas'
  | 'salsas_y_condimentos'
  | 'bebidas'
  | 'packaging'
  | 'productos_limpieza'
  | 'lacteos'
  | 'carbon_y_combustible';

export type SupplierStatus = 'active' | 'suspended';
export type Currency = 'COP' | 'USD';

// Mirrors SupplierResponse in services/api/models.py.
export interface Supplier {
  id: number;
  name: string;
  country: Country;
  categories: Category[];
  rate_per_unit: number;
  currency: Currency;
  updated_at: string;
  status: SupplierStatus;
  contact_email: string | null;
  notes: string | null;
}

// Mirrors SupplierCreate, with the backend-generated fields omitted.
export interface SupplierCreatePayload {
  name: string;
  country: Country;
  categories: Category[];
  rate_per_unit: number;
  currency: Currency;
  status: SupplierStatus;
  contact_email?: string;
  notes?: string;
}
