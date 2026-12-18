'use client';

import { useAuth } from '@/context/AuthContext';
import BackofficeNav from './BackofficeNav';

export default function AppShell({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, user, logout } = useAuth();

  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-[var(--color-border)] bg-[var(--color-card)] px-6 py-4 shadow-sm">
        <div className="max-w-5xl mx-auto flex flex-wrap items-center gap-3">
          <a href="/backoffice" className="w-8 h-8 rounded-lg bg-[var(--color-primary)] flex items-center justify-center text-white font-bold text-sm no-underline">HC</a>
          <a href="/backoffice" className="text-lg font-semibold no-underline">HealthCore Digital</a>
          {isAuthenticated && <BackofficeNav />}
          {isAuthenticated && (
            <div className="flex items-center gap-3 text-sm md:ml-auto">
              <span className="text-[var(--color-text-muted)]">{user?.email}</span>
              <button type="button" onClick={logout} className="rounded-md border border-[var(--color-border)] px-3 py-1.5 hover:bg-[var(--color-bg)]">
                Sign out
              </button>
            </div>
          )}
        </div>
      </header>
      <main className="flex-1 max-w-5xl mx-auto w-full px-4 py-8">{children}</main>
      <footer className="text-center text-sm text-[var(--color-text-muted)] py-4 border-t border-[var(--color-border)]">
        HealthCore Digital &copy; {new Date().getFullYear()}
      </footer>
    </div>
  );
}
