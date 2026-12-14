'use client';

import { useState, FormEvent } from 'react';
import { useAuth } from '@/context/AuthContext';
import Link from 'next/link';

export default function ForgotPasswordPage() {
  const { forgotPassword } = useAuth();
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await forgotPassword(email);
      setSubmitted(true);
    } catch (err) {
      const message = err instanceof Error ? err.message : '';
      if (message.includes('429') || message.includes('Too many')) {
        setError('⏳ Too many requests. Please try again in a few minutes.');
      } else {
        setError('⚠️ Could not connect to the server. Please check your connection.');
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className="mx-auto max-w-md rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm">
      <h1 className="mb-1 text-xl font-semibold">Forgot password</h1>
      <p className="mb-5 text-sm text-[var(--color-text-muted)]">
        Enter your email and we&apos;ll send a reset link if the account exists.
      </p>

      {submitted ? (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">
          <p>📧 If that email is registered, a password reset link has been sent.</p>
          <p className="mt-1">Please check your inbox (and spam folder).</p>
          <p className="mt-3"><Link href="/login" className="underline">Back to sign in</Link></p>
        </div>
      ) : (
        <>
          {error && <p className="mb-3 text-sm text-red-700" role="alert">{error}</p>}
          <form className="space-y-4" onSubmit={onSubmit}>
            <label className="block text-sm font-medium">
              Email
              <input
                className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2"
                type="email" autoComplete="email" required
                value={email} onChange={(e) => setEmail(e.target.value)}
                disabled={submitting}
              />
            </label>
            <button
              className="w-full rounded-lg bg-[var(--color-primary)] px-5 py-2.5 font-medium text-white disabled:opacity-60"
              type="submit" disabled={submitting}
            >
              {submitting ? 'Sending…' : 'Send reset link'}
            </button>
          </form>
          <p className="mt-4 text-sm">
            <Link href="/login" className="underline">Back to sign in</Link>
          </p>
        </>
      )}
    </section>
  );
}
