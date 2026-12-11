'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/context/AuthContext';

export function AuthGuard({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const { isAuthenticated, loading, sessionError } = useAuth();

  useEffect(() => {
    if (!loading && !sessionError && !isAuthenticated) {
      router.replace('/login');
    }
  }, [isAuthenticated, loading, sessionError, router]);

  if (loading) {
    return <div>Loading...</div>;
  }

  if (sessionError) return <p role="alert">{sessionError} Reload to try again.</p>;

  if (!isAuthenticated) {
    return null;
  }

  return <>{children}</>;
}
