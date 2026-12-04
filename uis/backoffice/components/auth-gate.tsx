"use client";

import { ReactNode, useEffect, useState } from "react";
import { getToken } from "@/lib/auth";
import { usePathname, useRouter } from "next/navigation";
import { track } from "@/lib/telemetry";

const publicPaths = new Set(["/login", "/register", "/forgot-password", "/reset-password"]);

function sectionForPath(pathname: string): "dashboard" | "inventory" | "suppliers" | "incidents" | "profile" {
  if (pathname === "/" ) return "dashboard";
  if (pathname.startsWith("/inventory")) return "inventory";
  if (pathname.startsWith("/suppliers")) return "suppliers";
  if (pathname.startsWith("/incidents") || pathname.startsWith("/incident-manager")) return "incidents";
  return "profile";
}

function pathnameCategory(pathname: string): "inventory" | "suppliers" | "incidents" | "profile" {
  if (pathname.startsWith("/inventory")) return "inventory";
  if (pathname.startsWith("/suppliers")) return "suppliers";
  if (pathname.startsWith("/incidents") || pathname.startsWith("/incident-manager")) return "incidents";
  return "profile";
}

export function AuthGate({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname() || "/";
  const [ready, setReady] = useState(false);
  const isPublicPath = publicPaths.has(pathname);

  useEffect(() => {
    if (isPublicPath) return;
    if (!getToken()) {
      track("session_expired", { route_category: pathnameCategory(pathname) });
      router.replace(`/login?next=${encodeURIComponent(pathname)}`);
      return;
    }
    queueMicrotask(() => setReady(true));
    track("section_viewed", { section: sectionForPath(pathname) });
  }, [isPublicPath, pathname, router]);

  // Render sign-in and account recovery pages immediately, including before
  // client hydration completes. These routes must remain reachable without a token.
  if (isPublicPath) return children;
  if (!ready) return null;
  return children;
}
