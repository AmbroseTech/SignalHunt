"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { apiFetch, clearTokens, getAccessToken, setTokens } from "@/lib/api";
import type { User } from "@/lib/types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, fullName: string, referralCode?: string) => Promise<void>;
  completeGoogleLogin: (code: string, state: string, redirectUri?: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = async () => {
    const token = getAccessToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await apiFetch<User>("/auth/me");
      setUser(me);
    } catch {
      clearTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const login = async (email: string, password: string) => {
    const data = await apiFetch<{ access_token: string; refresh_token: string; user: User }>(
      "/auth/login",
      { method: "POST", body: JSON.stringify({ email, password }) }
    );
    setTokens(data.access_token, data.refresh_token);
    setUser(data.user);
  };

  const register = async (email: string, password: string, fullName: string, referralCode?: string) => {
    const data = await apiFetch<{ access_token: string; refresh_token: string; user: User }>(
      "/auth/register",
      {
        method: "POST",
        body: JSON.stringify({
          email,
          password,
          full_name: fullName,
          referral_code: referralCode || undefined,
        }),
      }
    );
    setTokens(data.access_token, data.refresh_token);
    setUser(data.user);
  };

  const completeGoogleLogin = async (code: string, state: string, redirectUri?: string) => {
    const data = await apiFetch<{ access_token: string; refresh_token: string; user: User }>(
      "/auth/google/callback",
      {
        method: "POST",
        body: JSON.stringify({
          code,
          state,
          redirect_uri: redirectUri || undefined,
        }),
      }
    );
    setTokens(data.access_token, data.refresh_token);
    setUser(data.user);
  };

  const logout = async () => {
    const refreshToken = typeof window !== "undefined" ? localStorage.getItem("sh_refresh_token") : null;
    if (refreshToken) {
      try {
        await apiFetch("/auth/logout", {
          method: "POST",
          body: JSON.stringify({ refresh_token: refreshToken }),
        });
      } catch {
        // ignore network errors on logout
      }
    }
    clearTokens();
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, completeGoogleLogin, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
