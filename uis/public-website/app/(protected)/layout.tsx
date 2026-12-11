'use client';

import { AuthGuard } from '@/components/AuthGuard';
import { AuthProvider } from '@/context/AuthContext';

export default function ProtectedLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <AuthProvider restoreSession>
      <AuthGuard>{children}</AuthGuard>
    </AuthProvider>
  );
}
