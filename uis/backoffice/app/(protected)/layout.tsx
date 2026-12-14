'use client';

import { AuthProvider } from '@/context/AuthContext';
import { AuthGuard } from '@/components/AuthGuard';
import AppShell from '@/components/AppShell';

export default function ProtectedLayout({ children }: { children: React.ReactNode }) {
  return (
    <AuthProvider restoreSession>
      <AppShell>
        <AuthGuard>{children}</AuthGuard>
      </AppShell>
    </AuthProvider>
  );
}
