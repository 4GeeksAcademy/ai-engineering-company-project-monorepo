'use client';

import { AuthProvider } from '@/context/AuthContext';
import AppShell from '@/components/AppShell';

export default function PublicLayout({ children }: { children: React.ReactNode }) {
  return (
    <AuthProvider>
      <AppShell>{children}</AppShell>
    </AuthProvider>
  );
}
