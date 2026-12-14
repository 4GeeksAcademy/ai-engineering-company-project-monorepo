'use client';

import { useEffect } from 'react';
import { useRouter, usePathname } from 'next/navigation';
import { useAuth } from '@/context/AuthContext';

export function AuthGuard({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const { isAuthenticated, loading, sessionError } = useAuth();

  useEffect(() => {
    if (!loading && !isAuthenticated) {
      const next = encodeURIComponent(pathname || '/backoffice');
      router.replace(`/login?next=${next}`);
    }
  }, [isAuthenticated, loading, pathname, router]);

  if (loading) {
    return <p className="py-12 text-center text-[var(--color-text-muted)]">Checking your session…</p>;
  }
  if (sessionError) {
    return (
      <p role="alert" className="py-12 text-center text-red-700">
        {sessionError} <a href="/login" className="underline">Sign in again</a>.
      </p>
    );
  }
  if (!isAuthenticated) return null;
  return <>{children}</>;
}
