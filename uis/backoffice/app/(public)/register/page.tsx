'use client';

import { useState, FormEvent } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { useAuth } from '@/context/AuthContext';

export default function RegisterPage() {
  const router = useRouter();
  const { register } = useAuth();
  const [form, setForm] = useState({ email: '', password: '', invitation: '', name: '', phone: '', address: '' });
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const onChange = (e: React.ChangeEvent<HTMLInputElement>) => setForm({ ...form, [e.target.name]: e.target.value });

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await register(form.email, form.password, form.name, form.invitation, form.phone, form.address);
      router.replace('/backoffice');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Registration failed');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className="mx-auto max-w-md rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm">
      <h1 className="mb-1 text-xl font-semibold">Create a staff account</h1>
      <p className="mb-5 text-sm text-[var(--color-text-muted)]">Registration requires an invitation secret from your administrator.</p>
      {error && <p className="mb-3 text-sm text-red-700" role="alert">{error}</p>}
      <form className="space-y-4" onSubmit={onSubmit}>
        <label className="block text-sm font-medium">Email
          <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2" name="email" type="email" autoComplete="username" required value={form.email} onChange={onChange} disabled={submitting} />
        </label>
        <label className="block text-sm font-medium">Password
          <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2" name="password" type="password" autoComplete="new-password" minLength={8} maxLength={128} required value={form.password} onChange={onChange} disabled={submitting} />
        </label>
        <label className="block text-sm font-medium">Invitation secret
          <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2" name="invitation" type="password" autoComplete="off" required value={form.invitation} onChange={onChange} disabled={submitting} />
        </label>
        <label className="block text-sm font-medium">Full name
          <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2" name="name" autoComplete="name" required value={form.name} onChange={onChange} disabled={submitting} />
        </label>
        <label className="block text-sm font-medium">Phone
          <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2" name="phone" type="tel" value={form.phone} onChange={onChange} disabled={submitting} />
        </label>
        <label className="block text-sm font-medium">Address
          <input className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2" name="address" value={form.address} onChange={onChange} disabled={submitting} />
        </label>
        <button className="w-full rounded-lg bg-[var(--color-primary)] px-5 py-2.5 font-medium text-white disabled:opacity-60" type="submit" disabled={submitting}>
          {submitting ? 'Creating account…' : 'Create account'}
        </button>
      </form>
      <p className="mt-4 text-sm">Already registered? <Link href="/login" className="underline">Sign in</Link></p>
    </section>
  );
}
