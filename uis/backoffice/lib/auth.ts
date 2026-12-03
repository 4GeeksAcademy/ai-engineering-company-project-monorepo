"use client";

import { track } from "@/lib/telemetry";

export const TOKEN_KEY = "healthcore_access_token";
const INSUFFICIENT_STOCK_DETAIL = /^Insufficient stock for supply '([^'\r\n]{1,100})'\. Available: (\d+), requested: (\d+)\.$/;

type ApiErrorPayload = { detail?: unknown };

export class ApiRequestError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ApiRequestError";
  }
}

const SAFE_API_MESSAGES = new Set([
  "Incorrect email or password",
  "Current password is incorrect",
  "Invalid or expired reset token",
  "Supplier not found",
  "Email is already registered",
  "Only admins may list users",
  "Only admins may change roles",
  "Only admins may change account status",
  "Password changes must use the password recovery flow",
  "Profile not found",
  "A medical supply with this SKU already exists",
  "No successful incident analysis is available to export.",
  "The file is empty. Upload a CSV with a header row and at least one record.",
  "The file has no header row.",
  "The file is not valid UTF-8 text. Export it as a UTF-8 CSV.",
  "Upload a .csv file.",
  "The uploaded file could not be read. Please try again.",
  "The analysis results could not be exported. Please try again.",
]);

export function getToken(): string | null {
  return window.localStorage.getItem(TOKEN_KEY);
}

export function saveToken(token: string): void {
  window.localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  window.localStorage.removeItem(TOKEN_KEY);
}

export function apiError(payload: unknown, fallback = "The API request failed."): string {
  if (payload && typeof payload === "object" && "detail" in payload) {
    const detail = (payload as ApiErrorPayload).detail;
    if (Array.isArray(detail)) return "Please check the information and try again.";
    if (typeof detail === "string") {
      if (SAFE_API_MESSAGES.has(detail)) return detail;
      const insufficientStock = detail.match(INSUFFICIENT_STOCK_DETAIL);
      if (insufficientStock) {
        return `Insufficient stock for ${insufficientStock[1]}. Available: ${insufficientStock[2]}, requested: ${insufficientStock[3]}.`;
      }
    }
  }
  return fallback;
}

export async function readApiResponse<T>(response: Response, fallback: string): Promise<T> {
  const text = await response.text();
  let payload: unknown;
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch {
      throw new ApiRequestError(fallback);
    }
  }
  if (!response.ok) throw new ApiRequestError(apiError(payload, fallback));
  return payload as T;
}

export async function authFetch(path: string, options: RequestInit = {}): Promise<Response> {
  const token = getToken();
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData)) headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const startedAt = performance.now();
  const response = await fetch(`/api${path}`, { ...options, headers });
  track("api_latency_recorded", {
    route_category: routeCategory(path),
    duration_ms: Math.round(performance.now() - startedAt),
    status_code: response.status,
  });
  if (response.status >= 400) {
    track("api_request_failed", {
      route_category: routeCategory(path),
      status_code: response.status,
      error_code: apiErrorCode(response.status),
    });
  }
  if (response.status === 401) {
    clearToken();
    window.location.replace("/login");
  }
  return response;
}

function apiErrorCode(status: number): "unauthorized" | "forbidden" | "not_found" | "validation_error" | "conflict" | "server_error" {
  if (status === 401) return "unauthorized";
  if (status === 403) return "forbidden";
  if (status === 404) return "not_found";
  if (status === 422) return "validation_error";
  if (status === 409) return "conflict";
  return "server_error";
}

function routeCategory(path: string): "inventory" | "suppliers" | "incidents" | "auth" | "users" {
  if (path.startsWith("/inventory")) return "inventory";
  if (path.startsWith("/suppliers")) return "suppliers";
  if (path.startsWith("/incidents") || path.startsWith("/incident-manager")) return "incidents";
  if (path.startsWith("/auth")) return "auth";
  return "users";
}
