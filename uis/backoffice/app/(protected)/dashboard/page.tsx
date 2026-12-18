'use client';

import { useAuth } from '@/context/AuthContext';
import Link from 'next/link';

export default function DashboardPage() {
  const { user, logout } = useAuth();

  return (
    <div className="space-y-6">
      {/* Welcome */}
      <section className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm">
        <h1 className="text-2xl font-bold mb-1">
          Welcome, {user?.name || user?.email || 'Staff member'}
        </h1>
        <p className="text-[var(--color-text-muted)]">
          Signed in as <strong>{user?.email}</strong>
          {user?.role && <span> &middot; Role: {user.role}</span>}
        </p>
      </section>

      {/* Quick actions */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <Link
          href="/incidents"
          className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-5 shadow-sm transition hover:border-[var(--color-primary)] hover:opacity-85 no-underline"
        >
          <div className="text-3xl mb-2">📋</div>
          <h3 className="font-semibold">Incident Analyzer</h3>
          <p className="text-sm text-[var(--color-text-muted)]">Upload and analyze incident reports</p>
        </Link>

        <Link
          href="/suppliers"
          className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-5 shadow-sm transition hover:border-[var(--color-primary)] hover:opacity-85 no-underline"
        >
          <div className="text-3xl mb-2">🏢</div>
          <h3 className="font-semibold">Supplier Directory</h3>
          <p className="text-sm text-[var(--color-text-muted)]">Manage clinical and technology suppliers</p>
        </Link>

        <Link
          href="/talent-pipeline-tracker"
          className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-5 shadow-sm transition hover:border-[var(--color-primary)] hover:opacity-85 no-underline"
        >
          <div className="text-3xl mb-2">👥</div>
          <h3 className="font-semibold">Talent Pipeline</h3>
          <p className="text-sm text-[var(--color-text-muted)]">Track candidate recruitment progress</p>
        </Link>

        <Link
          href="/account/profile"
          className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-5 shadow-sm transition hover:border-[var(--color-primary)] hover:opacity-85 no-underline"
        >
          <div className="text-3xl mb-2">👤</div>
          <h3 className="font-semibold">My Profile</h3>
          <p className="text-sm text-[var(--color-text-muted)]">View and update your account details</p>
        </Link>

        <Link
          href="/account/change-password"
          className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-5 shadow-sm transition hover:border-[var(--color-primary)] hover:opacity-85 no-underline"
        >
          <div className="text-3xl mb-2">🔑</div>
          <h3 className="font-semibold">Change Password</h3>
          <p className="text-sm text-[var(--color-text-muted)]">Update your login credentials</p>
        </Link>
      </div>

      {/* Sign out */}
      <div className="text-center">
        <button
          onClick={logout}
          className="rounded-md border border-[var(--color-border)] px-4 py-2 text-sm hover:bg-[var(--color-bg)]"
          type="button"
        >
          Sign out
        </button>
      </div>
    </div>
  );
}
