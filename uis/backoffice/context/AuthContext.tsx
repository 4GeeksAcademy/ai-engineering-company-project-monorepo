'use client';

import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { getToken, removeToken, saveToken } from '@/lib/auth';
import { apiClient } from '@/lib/apiClient';

export interface User {
  id: string;
  email: string;
  role: string;
  name: string;
  phone?: string;
  address?: string;
}

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  loading: boolean;
  sessionError: string;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
  register: (email: string, password: string, name: string, invitation: string, phone?: string, address?: string) => Promise<void>;
  changePassword: (currentPassword: string, newPassword: string) => Promise<void>;
  forgotPassword: (email: string) => Promise<void>;
  resetPassword: (token: string, newPassword: string) => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children, restoreSession = false }: { children: React.ReactNode; restoreSession?: boolean }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(restoreSession);
  const [sessionError, setSessionError] = useState('');

  const refreshUser = useCallback(async () => {
    try {
      const { id, email, role, profile } = await apiClient.get<{
        id: string; email: string; role: string;
        profile: { name?: string; phone?: string; address?: string } | null;
      }>('/auth/me');
      setUser({ id, email, role, name: profile?.name ?? '', phone: profile?.phone, address: profile?.address });
    } catch (error) {
      if (getToken()) setSessionError(error instanceof Error ? error.message : 'Unable to load your session.');
      throw error;
    }
  }, []);

  useEffect(() => {
    const init = async () => {
      if (restoreSession && getToken()) {
        try { await refreshUser(); } catch { /* sessionError already set */ }
      }
      setLoading(false);
    };
    void init();
  }, [restoreSession, refreshUser]);

  const login = useCallback(async (email: string, password: string) => {
    const res = await apiClient.post<{ access_token: string }>('/auth/login', { email, password }, { publicRequest: true });
    if (!res.access_token) throw new Error('Login did not return an access token.');
    saveToken(res.access_token);
    setSessionError('');
    await refreshUser();
  }, [refreshUser]);

  const register = useCallback(
    async (email: string, password: string, name: string, invitation: string, phone?: string, address?: string) => {
      await apiClient.post('/users', { email, password, name, phone, address }, {
        publicRequest: true,
        headers: { 'X-Registration-Secret': invitation },
      });
      await login(email, password);
    },
    [login],
  );

  const forgotPassword = useCallback(async (email: string) => {
    await apiClient.post('/auth/forgot-password', { email }, { publicRequest: true });
  }, []);

  const resetPassword = useCallback(async (token: string, newPassword: string) => {
    await apiClient.post('/auth/reset-password', { token, new_password: newPassword }, { publicRequest: true });
  }, []);

  const changePassword = useCallback(async (currentPassword: string, newPassword: string) => {
    await apiClient.post('/auth/change-password', { current_password: currentPassword, new_password: newPassword });
  }, []);

  const logout = useCallback(() => {
    removeToken();
    setUser(null);
    if (typeof window !== 'undefined') window.location.href = '/login';
  }, []);

  return (
    <AuthContext.Provider value={{
      user, isAuthenticated: user !== null, loading, sessionError,
      login, logout, refreshUser, register, forgotPassword, resetPassword, changePassword,
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (ctx === undefined) throw new Error('useAuth must be used within an AuthProvider');
  return ctx;
}
