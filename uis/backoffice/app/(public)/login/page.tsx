'use client';

import { Suspense, useState, FormEvent } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import Link from 'next/link';
import { useAuth } from '@/context/AuthContext';

function safeNext(raw: string | null): string {
  if (!raw) return '/backoffice';
  // Only allow internal absolute paths; block protocol-relative and absolute URLs.
  if (!raw.startsWith('/') || raw.startsWith('//')) return '/backoffice';
  return raw;
}

function LoginForm() {
  const router = useRouter();
  const params = useSearchParams();
  const next = safeNext(params.get('next'));
  const { login, loading } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await login(email, password);
      router.replace(next);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sign-in failed');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className="mx-auto max-w-md rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm">
      <h1 className="mb-1 text-xl font-semibold">Staff sign in</h1>
      <p className="mb-5 text-sm text-[var(--color-text-muted)]">HealthCore Digital backoffice — internal staff only.</p>
      {error && <p className="mb-3 text-sm text-red-700" role="alert">{error}</p>}
      <form className="space-y-4" onSubmit={onSubmit}>
        <label className="block text-sm font-medium">
          Email
          <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2" type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} disabled={submitting || loading} />
        </label>
        <label className="block text-sm font-medium">
          Password
          <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} disabled={submitting || loading} />
        </label>
        <button className="w-full rounded-lg bg-[var(--color-primary)] px-5 py-2.5 font-medium text-white disabled:opacity-60" type="submit" disabled={submitting || loading}>
          {submitting ? 'Signing in…' : 'Sign in'}
        </button>
      </form>
      <p className="mt-4 text-sm">Need an account? <Link href="/register" className="underline">Register</Link></p>
      <p className="mt-1 text-sm"><Link href="/forgot-password" className="underline">Forgot your password?</Link></p>
    </section>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={<p className="py-12 text-center text-[var(--color-text-muted)]">Loading…</p>}>
      <LoginForm />
    </Suspense>
  );
}
