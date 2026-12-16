'use client';

import { Suspense, useState, FormEvent, useEffect } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useAuth } from '@/context/AuthContext';
import Link from 'next/link';

function ResetForm() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const { resetPassword } = useAuth();
  const token = searchParams.get('token') || '';
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');

    if (password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }

    if (!token) {
      setError('Missing reset token. Use the full link from your email.');
      return;
    }

    setSubmitting(true);
    try {
      await resetPassword(token, password);
      setSubmitted(true);
    } catch (err) {
      const message = err instanceof Error ? err.message : '';
      if (message.includes('expired')) {
        setError('⏳ This reset link has expired. Please request a new one.');
      } else if (message.includes('used')) {
        setError('🔁 This reset link has already been used. Please request a new one.');
      } else if (message.includes('429') || message.includes('Too many')) {
        setError('⏳ Too many attempts. Please try again later.');
      } else if (message.includes('Invalid') || message.includes('422')) {
        setError('⚠️ This reset link is invalid. Please request a new one.');
      } else {
        setError('⚠️ Could not reset your password. Please try again.');
      }
    } finally {
      setSubmitting(false);
    }
  };

  // Redirect to login after successful reset
  useEffect(() => {
    if (submitted) {
      const timer = setTimeout(() => {
        router.push('/login');
      }, 3000);
      return () => clearTimeout(timer);
    }
  }, [submitted, router]);

  if (submitted) {
    return (
      <section className="mx-auto max-w-md rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm">
        <h1 className="mb-1 text-xl font-semibold">Password reset</h1>
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">
          <p>✅ Your password has been reset. Redirecting to sign in…</p>
        </div>
      </section>
    );
  }

  if (!token) {
    return (
      <section className="mx-auto max-w-md rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm">
        <h1 className="mb-1 text-xl font-semibold">Reset password</h1>
        <div className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
          <p>⚠️ Missing reset token. Use the full link from your email.</p>
          <p className="mt-3"><Link href="/forgot-password" className="underline">Request a new reset link</Link></p>
        </div>
      </section>
    );
  }

  return (
    <section className="mx-auto max-w-md rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm">
      <h1 className="mb-1 text-xl font-semibold">Reset password</h1>
      <p className="mb-5 text-sm text-[var(--color-text-muted)]">Enter your new password below.</p>
      {error && <p className="mb-3 text-sm text-red-700" role="alert">{error}</p>}
      <form className="space-y-4" onSubmit={onSubmit}>
        <label className="block text-sm font-medium">
          New password
          <input
            className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2"
            type="password" minLength={8} maxLength={128} required
            value={password} onChange={(e) => setPassword(e.target.value)}
            disabled={submitting}
          />
        </label>
        <label className="block text-sm font-medium">
          Confirm new password
          <input
            className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2"
            type="password" minLength={8} maxLength={128} required
            value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)}
            disabled={submitting}
          />
        </label>
        <button
          className="w-full rounded-lg bg-[var(--color-primary)] px-5 py-2.5 font-medium text-white disabled:opacity-60"
          type="submit" disabled={submitting}
        >
          {submitting ? 'Resetting…' : 'Reset password'}
        </button>
      </form>
      <p className="mt-4 text-sm">
        <Link href="/forgot-password" className="underline">Request a new reset link</Link>
      </p>
    </section>
  );
}

export default function ResetPasswordPage() {
  return (
    <Suspense fallback={<p className="py-12 text-center text-[var(--color-text-muted)]">Loading…</p>}>
      <ResetForm />
    </Suspense>
  );
}
