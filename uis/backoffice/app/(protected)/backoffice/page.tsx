"use client";

/**
 * Backoffice landing page — staff-tools overview.
 *
 * Serves at /backoffice as the staff-tools entry point with links
 * to the Incident Analyzer, Supplier Directory, and Talent Pipeline Tracker.
 */

export default function BackofficeLandingPage() {
  return (
    <div className="space-y-8">
      {/* Hero */}
      <section className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-8 text-center shadow-sm">
        <div className="text-5xl mb-3">🏥</div>
        <h2 className="text-2xl font-bold mb-2">HealthCore Digital Backoffice</h2>
        <p className="text-[var(--color-text-muted)] max-w-xl mx-auto">
          Internal tools for managing clinic operations, supplier relationships, and talent acquisition.
          Select a tool below to get started.
        </p>
      </section>

      {/* Tool cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {/* Incident Analyzer */}
        <a
          href="/incidents"
          className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm transition hover:border-[var(--color-primary)] hover:opacity-85 no-underline block"
        >
          <div className="text-4xl mb-2">📋</div>
          <h3 className="text-lg font-semibold mb-1">Incident Analyzer</h3>
          <p className="text-sm text-[var(--color-text-muted)]">
            Upload CSV incident reports, validate records, compute satisfaction metrics,
            and download results. Powered by the HealthCore Incident API.
          </p>
          <div className="mt-3 text-xs text-[var(--color-text-muted)]">
            Requires: Incident API (port 8001) &bull; Supplier API (port 8002) for auth
          </div>
        </a>

        {/* Supplier Directory */}
        <a
          href="/suppliers"
          className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm transition hover:border-[var(--color-primary)] hover:opacity-85 no-underline block"
        >
          <div className="text-4xl mb-2">🏢</div>
          <h3 className="text-lg font-semibold mb-1">Supplier Directory</h3>
          <p className="text-sm text-[var(--color-text-muted)]">
            Manage clinical and technology suppliers across the US and UK.
            Track rates, compliance agreements, and supplier status.
          </p>
          <div className="mt-3 text-xs text-[var(--color-text-muted)]">
            Requires: Supplier API (port 8002)
          </div>
        </a>

        {/* Inventory Management */}
        <a
          href="/inventory/products"
          className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm transition hover:border-[var(--color-primary)] hover:opacity-85 no-underline block"
        >
          <div className="text-4xl mb-2">📦</div>
          <h3 className="text-lg font-semibold mb-1">Inventory Management</h3>
          <p className="text-sm text-[var(--color-text-muted)]">
            Track medical supplies, receive deliveries, record consumption,
            and view movement history across all HealthCore clinics.
          </p>
          <div className="mt-3 text-xs text-[var(--color-text-muted)]">
            Requires: Supplier API (port 8002) for auth and inventory data
          </div>
        </a>

        {/* Talent Pipeline Tracker */}
        <a
          href="/talent-pipeline-tracker"
          className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm transition hover:border-[var(--color-primary)] hover:opacity-85 no-underline block"
        >
          <div className="text-4xl mb-2">👥</div>
          <h3 className="text-lg font-semibold mb-1">Talent Pipeline Tracker</h3>
          <p className="text-sm text-[var(--color-text-muted)]">
            Track recruitment candidates through the hiring pipeline.
            Manage applications, interviews, and offers.
          </p>
          <div className="mt-3 text-xs text-[var(--color-text-muted)]">
            Uses the 4Geeks Talent Tracker API by default.
          </div>
        </a>
      </div>

      {/* Quick status */}
      <section className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm">
        <h3 className="text-lg font-semibold mb-3">Service Status</h3>
        <div className="space-y-3 text-sm">
          <div className="flex items-center gap-3">
            <span className="w-4 h-4 rounded-full bg-emerald-500" />
            <span className="font-medium">Incident API</span>
            <span className="text-[var(--color-text-muted)]">— port 8001</span>
          </div>
          <div className="flex items-center gap-3">
            <span className="w-4 h-4 rounded-full bg-emerald-500" />
            <span className="font-medium">Supplier API</span>
            <span className="text-[var(--color-text-muted)]">— port 8002</span>
          </div>
          <div className="flex items-center gap-3">
            <span className="w-4 h-4 rounded-full bg-amber-500" />
            <span className="font-medium">Talent Tracker API</span>
            <span className="text-[var(--color-text-muted)]">— external service</span>
          </div>
        </div>
      </section>
    </div>
  );
}
