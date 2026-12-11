import type {
  CountryCode,
  CurrencyCode,
  Customer,
  Location,
  MenuItem,
  Money,
  Sale,
  Supplier,
} from "../types/models.js";

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isNonEmptyString(value: unknown): value is string {
  return typeof value === "string" && value.trim().length > 0;
}

function isEntityId(value: unknown): value is string {
  return isNonEmptyString(value);
}

function isCountryCode(value: unknown): value is CountryCode {
  return value === "CO" || value === "US";
}

function isCurrencyCode(value: unknown): value is CurrencyCode {
  return value === "COP" || value === "USD";
}

export function isMoney(value: unknown): value is Money {
  return (
    isRecord(value) &&
    Number.isSafeInteger(value.amountMinorUnits) &&
    isCurrencyCode(value.currency)
  );
}

export function isLocation(value: unknown): value is Location {
  if (
    !isRecord(value) ||
    !isEntityId(value.id) ||
    !isNonEmptyString(value.name) ||
    !isCountryCode(value.country) ||
    !isNonEmptyString(value.timezone)
  ) {
    return false;
  }

  try {
    new Intl.DateTimeFormat("en-US", { timeZone: value.timezone });
    return true;
  } catch {
    return false;
  }
}

export function isMenuItem(value: unknown): value is MenuItem {
  return (
    isRecord(value) &&
    isEntityId(value.id) &&
    isNonEmptyString(value.name) &&
    isNonEmptyString(value.category) &&
    isMoney(value.price)
  );
}

export function isSale(value: unknown): value is Sale {
  if (
    !isRecord(value) ||
    !isEntityId(value.id) ||
    !isEntityId(value.locationId) ||
    !isMoney(value.total) ||
    typeof value.occurredAt !== "string" ||
    !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,3})?Z$/.test(value.occurredAt)
  ) {
    return false;
  }

  const parsedDate = new Date(value.occurredAt);
  return (
    Number.isFinite(parsedDate.getTime()) &&
    parsedDate.toISOString().slice(0, 10) === value.occurredAt.slice(0, 10)
  );
}

export function isSupplier(value: unknown): value is Supplier {
  return (
    isRecord(value) &&
    isEntityId(value.id) &&
    isCountryCode(value.country) &&
    isNonEmptyString(value.category)
  );
}

function isEntityIdArray(value: unknown): value is string[] {
  return Array.isArray(value) && value.every(isEntityId);
}

export function isCustomer(value: unknown): value is Customer {
  return (
    isRecord(value) &&
    isEntityId(value.id) &&
    isEntityIdArray(value.orderIds) &&
    isEntityIdArray(value.preferredMenuItemIds)
  );
}