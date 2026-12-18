'use client';

import { useState, FormEvent } from 'react';
import { useAuth } from '@/context/AuthContext';

export default function ChangePasswordPage() {
  const { changePassword } = useAuth();
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const [confirm, setConfirm] = useState('');
  const [error, setError] = useState('');
  const [done, setDone] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    if (next !== confirm) { setError('New passwords do not match.'); return; }
    if (next === current) { setError('New password must differ from the current one.'); return; }
    setSubmitting(true);
    try {
      await changePassword(current, next);
      setDone(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not change your password.');
    } finally {
      setSubmitting(false);
    }
  };

  if (done) {
    return <p className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6">Your password has been changed.</p>;
  }

  return (
    <section className="mx-auto max-w-md rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm">
      <h1 className="mb-4 text-xl font-semibold">Change password</h1>
      {error && <p className="mb-3 text-sm text-red-700" role="alert">{error}</p>}
      <form className="space-y-4" onSubmit={onSubmit}>
        <label className="block text-sm font-medium">Current password
          <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2" type="password" required value={current} onChange={(e) => setCurrent(e.target.value)} disabled={submitting} />
        </label>
        <label className="block text-sm font-medium">New password
          <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2" type="password" minLength={8} maxLength={128} required value={next} onChange={(e) => setNext(e.target.value)} disabled={submitting} />
        </label>
        <label className="block text-sm font-medium">Confirm new password
          <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2" type="password" minLength={8} maxLength={128} required value={confirm} onChange={(e) => setConfirm(e.target.value)} disabled={submitting} />
        </label>
        <button className="w-full rounded-lg bg-[var(--color-primary)] px-5 py-2.5 font-medium text-white disabled:opacity-60" type="submit" disabled={submitting}>
          {submitting ? 'Saving…' : 'Change password'}
        </button>
      </form>
    </section>
  );
}
