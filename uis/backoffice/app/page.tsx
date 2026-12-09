"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

/**
 * / → redirect to /backoffice.
 * The former Incident Analyzer has moved to /incidents.
 */
export default function HomePage() {
  const router = useRouter();
  useEffect(() => {
    router.replace("/backoffice");
  });
  return (
    <div className="text-center py-8 text-[var(--color-text-muted)]">
      <div className="animate-spin w-8 h-8 border-4 border-[var(--color-primary)] border-t-transparent rounded-full mx-auto mb-3" />
      <p>Redirecting to the backoffice landing page…</p>
    </div>
  );
}
