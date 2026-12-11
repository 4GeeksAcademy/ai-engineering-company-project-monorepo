export type EntityId = string;
export type CountryCode = "CO" | "US";
export type CurrencyCode = "COP" | "USD";

export interface Money {
  amountMinorUnits: number;
  currency: CurrencyCode;
}

export interface Location {
  id: EntityId;
  name: string;
  country: CountryCode;
  timezone: string;
}

export interface MenuItem {
  id: EntityId;
  name: string;
  category: string;
  price: Money;
}

export interface Sale {
  id: EntityId;
  locationId: EntityId;
  occurredAt: string;
  total: Money;
}

export interface Supplier {
  id: EntityId;
  country: CountryCode;
  category: string;
}

export interface Customer {
  id: EntityId;
  orderIds: EntityId[];
  preferredMenuItemIds: EntityId[];
}