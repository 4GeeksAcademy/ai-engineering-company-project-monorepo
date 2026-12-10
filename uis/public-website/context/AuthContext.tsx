'use client';

import React, { createContext, useContext, useEffect, useState } from 'react';
import { getToken, removeToken, saveToken } from '@/lib/auth';
import { apiClient } from '@/lib/apiClient';

interface User {
  id: string;
  email: string;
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
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children, restoreSession = false }: { children: React.ReactNode; restoreSession?: boolean }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(restoreSession);
  const [sessionError, setSessionError] = useState('');

  useEffect(() => {
    const initializeAuth = async () => {
      const token = getToken();
      if (restoreSession && token) {
        try {
          await refreshUser();
        } catch (error) {
          setSessionError(error instanceof Error ? error.message : 'Unable to load your session.');
        }
      }
      setLoading(false);
    };

    initializeAuth();
  }, [restoreSession]);

  const refreshUser = async () => {
    const { id, email, profile } = await apiClient.get<{
      id: string; email: string; profile: Pick<User, 'name' | 'phone' | 'address'> | null;
    }>('/auth/me');
    setUser({ id, email, name: profile?.name ?? '', phone: profile?.phone, address: profile?.address });
  };

  const login = async (email: string, password: string) => {
    const response = await apiClient.post<{ access_token: string }>('/auth/login', {
      email, password,
    }, { publicRequest: true });
    if (!response.access_token) throw new Error('Login did not return an access token.');
    saveToken(response.access_token);
    await refreshUser();
  };

  const register = async (
    email: string,
    password: string,
    name: string,
    invitation: string,
    phone?: string,
    address?: string
  ) => {
    await apiClient.post('/users', { email, password, name, phone, address }, {
      publicRequest: true,
      headers: { 'X-Registration-Secret': invitation },
    });
    await login(email, password);
  };

  const logout = () => {
    removeToken();
    setUser(null);
    if (typeof window !== 'undefined') {
      window.location.href = '/login';
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: user !== null,
        loading,
        sessionError,
        login,
        logout,
        refreshUser,
        register,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
