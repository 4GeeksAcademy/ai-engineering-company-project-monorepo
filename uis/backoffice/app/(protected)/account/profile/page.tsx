'use client';

import { useState, FormEvent, useEffect } from 'react';
import { useAuth } from '@/context/AuthContext';
import { apiClient } from '@/lib/apiClient';

export default function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [address, setAddress] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        await refreshUser();
      } catch {
        // error handled by AuthContext
      } finally {
        setLoading(false);
      }
    };
    void load();
  }, [refreshUser]);

  useEffect(() => {
    if (user) {
      setName(user.name || '');
      setPhone(user.phone || '');
      setAddress(user.address || '');
    }
  }, [user]);

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setSubmitting(true);
    try {
      await apiClient.put('/profiles/me', { name, phone, address });
      setSuccess('Profile updated successfully.');
      await refreshUser();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update profile.');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <p className="py-12 text-center text-[var(--color-text-muted)]">
        Loading profile…
      </p>
    );
  }

  return (
    <section className="mx-auto max-w-md rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] p-6 shadow-sm">
      <h1 className="mb-1 text-xl font-semibold">My profile</h1>
      <p className="mb-5 text-sm text-[var(--color-text-muted)]">
        Update your personal information.
      </p>

      {error && <p className="mb-3 text-sm text-red-700" role="alert">{error}</p>}
      {success && <p className="mb-3 text-sm text-emerald-700" role="status">{success}</p>}

      <form className="space-y-4" onSubmit={onSubmit}>
        <label className="block text-sm font-medium">
          Email
          <input
            className="mt-1 block w-full rounded-md border border-[var(--color-border)] bg-gray-100 p-2 text-[var(--color-text-muted)]"
            type="email" value={user?.email || ''} disabled
          />
          <span className="text-xs text-[var(--color-text-muted)]">Email cannot be changed.</span>
        </label>

        <label className="block text-sm font-medium">
          Full name
          <input
            className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2"
            name="name" autoComplete="name" required
            value={name} onChange={(e) => setName(e.target.value)}
            disabled={submitting}
          />
        </label>

        <label className="block text-sm font-medium">
          Phone
          <input
            className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2"
            name="phone" type="tel"
            value={phone} onChange={(e) => setPhone(e.target.value)}
            disabled={submitting}
          />
        </label>

        <label className="block text-sm font-medium">
          Address
          <input
            className="mt-1 block w-full rounded-md border border-[var(--color-border)] p-2"
            name="address"
            value={address} onChange={(e) => setAddress(e.target.value)}
            disabled={submitting}
          />
        </label>

        <button
          className="w-full rounded-lg bg-[var(--color-primary)] px-5 py-2.5 font-medium text-white disabled:opacity-60"
          type="submit" disabled={submitting}
        >
          {submitting ? 'Saving…' : 'Save changes'}
        </button>
      </form>
    </section>
  );
}
