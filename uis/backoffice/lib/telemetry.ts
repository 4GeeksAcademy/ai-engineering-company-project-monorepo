const SCHEMA_VERSION = "1.0.0";
const FLUSH_INTERVAL_MS = 10_000;
const MAX_QUEUE_SIZE = 20;
const MAX_RETRIES = 3;
const SESSION_KEY = "healthcore_telemetry_session_id";
const TOKEN_KEY = "healthcore_access_token";

export type TelemetryEvent = {
  eventId: string;
  timestamp: string;
  sessionId: string;
  userId: string;
  event_type: string;
  schemaVersion: string;
  requestId: string;
  properties: Record<string, unknown>;
};

const queue: TelemetryEvent[] = [];
let flushTimer: number | null = null;

function frontendRouteCategory(): "website_home" | "appointment_form" | "backoffice_dashboard" | "inventory" | "suppliers" | "incidents" {
  const path = window.location.pathname;
  if (path === "/") return "backoffice_dashboard";
  if (path.startsWith("/inventory")) return "inventory";
  if (path.startsWith("/suppliers")) return "suppliers";
  if (path.startsWith("/incidents") || path.startsWith("/incident-manager")) return "incidents";
  return "backoffice_dashboard";
}

function uuid(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  const random = new Uint8Array(16);
  if (typeof crypto !== "undefined" && typeof crypto.getRandomValues === "function") {
    crypto.getRandomValues(random);
  } else {
    for (let index = 0; index < random.length; index += 1) random[index] = Math.floor(Math.random() * 256);
  }
  random[6] = (random[6] & 0x0f) | 0x40;
  random[8] = (random[8] & 0x3f) | 0x80;
  const hex = Array.from(random, (byte) => byte.toString(16).padStart(2, "0")).join("");
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

function getSessionId(): string {
  if (typeof window === "undefined") return uuid();
  let sessionId = window.sessionStorage.getItem(SESSION_KEY);
  if (!sessionId) {
    sessionId = uuid();
    window.sessionStorage.setItem(SESSION_KEY, sessionId);
  }
  return sessionId;
}

function getUserId(): string {
  if (typeof window === "undefined") return "anonymous";
  const token = window.localStorage.getItem(TOKEN_KEY);
  if (!token) return "anonymous";
  try {
    const payload = token.split(".")[1];
    if (!payload) return "anonymous";
    const normalized = payload.replace(/-/g, "+").replace(/_/g, "/");
    const decoded = JSON.parse(window.atob(normalized));
    return typeof decoded.sub === "string" ? decoded.sub : "anonymous";
  } catch {
    return "anonymous";
  }
}

function buildEvent(eventType: string, properties: Record<string, unknown>): TelemetryEvent {
  return {
    eventId: uuid(),
    timestamp: new Date().toISOString(),
    sessionId: getSessionId(),
    userId: getUserId(),
    event_type: eventType,
    schemaVersion: SCHEMA_VERSION,
    requestId: uuid(),
    properties,
  };
}

async function postBatch(events: TelemetryEvent[], attempt = 0): Promise<boolean> {
  const endpoint = process.env.NEXT_PUBLIC_TELEMETRY_ENDPOINT;
  if (!endpoint) return false;

  try {
    const response = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ events }),
      keepalive: true,
    });
    if (!response.ok) {
      if (attempt < MAX_RETRIES - 1) {
        await new Promise((resolve) => window.setTimeout(resolve, 250 * 2 ** attempt));
        return postBatch(events, attempt + 1);
      }
      return false;
    }
    return true;
  } catch {
    if (attempt < MAX_RETRIES - 1) {
      await new Promise((resolve) => window.setTimeout(resolve, 250 * 2 ** attempt));
      return postBatch(events, attempt + 1);
    }
    return false;
  }
}

export async function flush(): Promise<void> {
  if (queue.length === 0) return;
  const batch = queue.splice(0, 20);
  const sent = await postBatch(batch);
  if (!sent) {
    queue.unshift(...batch);
  }
}

function scheduleFlush(): void {
  if (flushTimer) return;
  flushTimer = window.setTimeout(() => {
    flushTimer = null;
    void flush();
  }, FLUSH_INTERVAL_MS);
}

export function track(eventType: string, properties: Record<string, unknown>): void {
  queue.push(buildEvent(eventType, properties));
  scheduleFlush();
  if (queue.length >= MAX_QUEUE_SIZE) void flush();
}

if (typeof window !== "undefined") {
  window.addEventListener("visibilitychange", () => {
    if (document.visibilityState !== "hidden" || queue.length === 0) return;
    const batch = queue.splice(0, 20);
    const endpoint = process.env.NEXT_PUBLIC_TELEMETRY_ENDPOINT;
    if (endpoint) {
      const sent = navigator.sendBeacon(endpoint, new Blob([JSON.stringify({ events: batch })], { type: "application/json" }));
      if (!sent) queue.unshift(...batch);
    } else {
      queue.unshift(...batch);
    }
  });

  window.addEventListener("error", (event) => {
    track("frontend_error_caught", {
      route_category: frontendRouteCategory() === "website_home" ? "website" : frontendRouteCategory(),
      error_code: event.error instanceof Error ? "render_error" : "unknown_error",
    });
  });

  window.addEventListener("unhandledrejection", () => {
    track("frontend_error_caught", {
      route_category: frontendRouteCategory() === "website_home" ? "website" : frontendRouteCategory(),
      error_code: "unknown_error",
    });
  });

  window.addEventListener("load", () => {
    const navigation = performance.getEntriesByType("navigation")[0] as PerformanceNavigationTiming | undefined;
    if (navigation) {
      track("frontend_web_vital_recorded", {
        route_category: frontendRouteCategory(),
        metric_name: "TTFB",
        metric_value: Math.round(navigation.responseStart),
      });
    }
  });

  if (typeof PerformanceObserver !== "undefined") {
    try {
      const lcpObserver = new PerformanceObserver((list) => {
        const latest = list.getEntries().at(-1);
        if (latest) {
          track("frontend_web_vital_recorded", {
            route_category: frontendRouteCategory(),
            metric_name: "LCP",
            metric_value: Math.round(latest.startTime),
          });
        }
      });
      lcpObserver.observe({ type: "largest-contentful-paint", buffered: true });

      const clsObserver = new PerformanceObserver((list) => {
        let clsValue = 0;
        for (const entry of list.getEntries()) {
          const layoutShift = entry as PerformanceEntry & { hadRecentInput?: boolean; value?: number };
          if (!layoutShift.hadRecentInput) clsValue += layoutShift.value || 0;
        }
        if (clsValue > 0) {
          track("frontend_web_vital_recorded", {
            route_category: frontendRouteCategory(),
            metric_name: "CLS",
            metric_value: Number(clsValue.toFixed(4)),
          });
        }
      });
      clsObserver.observe({ type: "layout-shift", buffered: true });
    } catch {
      // Unsupported PerformanceObserver entry types are ignored.
    }
  }
}
