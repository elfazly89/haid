import React, { createContext, useContext, useEffect, useState, ReactNode } from 'react';
import { api, loadToken, setToken } from './api';
import type { IngatanAdat } from './fiqhTypes';

export type PreviousHaidPeriod = {
  start: string; // YYYY-MM-DD
  end: string;
};

export type User = {
  id: string;
  email: string;
  full_name: string;
  birth_date?: string | null;
  kebiasaan_haid_hari: number;
  has_history: boolean;
  previous_haid_periods: PreviousHaidPeriod[];
  created_at: string;
  ingatan_adat?: IngatanAdat;
};

type AuthContextType = {
  user: User | null;
  loading: boolean;
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (data: {
    email: string;
    password: string;
    full_name: string;
    birth_date?: string;
    kebiasaan_haid_hari?: number;
    previous_haid_periods?: PreviousHaidPeriod[];
  }) => Promise<void>;
  signOut: () => Promise<void>;
  refreshUser: () => Promise<void>;
  updateProfile: (data: Partial<User>) => Promise<void>;
};

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      const token = await loadToken();
      if (token) {
        try {
          const res = await api.get<User>('/auth/me');
          setUser(res.data);
        } catch {
          await setToken(null);
        }
      }
      setLoading(false);
    })();
  }, []);

  const signIn = async (email: string, password: string) => {
    const res = await api.post('/auth/login', { email, password });
    await setToken(res.data.access_token);
    setUser(res.data.user);
  };

  const signUp = async (data: any) => {
    const res = await api.post('/auth/register', data);
    await setToken(res.data.access_token);
    setUser(res.data.user);
  };

  const signOut = async () => {
    await setToken(null);
    setUser(null);
  };

  const refreshUser = async () => {
    const res = await api.get<User>('/auth/me');
    setUser(res.data);
  };

  const updateProfile = async (data: Partial<User>) => {
    const res = await api.put<User>('/auth/profile', data);
    setUser(res.data);
  };

  return (
    <AuthContext.Provider value={{ user, loading, signIn, signUp, signOut, refreshUser, updateProfile }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be inside AuthProvider');
  return ctx;
}
