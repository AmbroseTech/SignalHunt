"use client";

import React, { useState } from "react";
import { apiFetch } from "@/lib/api";

interface GoogleSignInButtonProps {
  label?: string;
  onError?: (msg: string) => void;
}

export function GoogleSignInButton({
  label = "Continue with Google",
  onError,
}: GoogleSignInButtonProps) {
  const [loading, setLoading] = useState(false);

  const handleClick = async () => {
    setLoading(true);
    try {
      const redirectUri =
        typeof window !== "undefined" ? `${window.location.origin}/auth/google/callback` : "";
      const params = redirectUri ? `?redirect_uri=${encodeURIComponent(redirectUri)}` : "";
      const data = await apiFetch<{ configured: boolean; auth_url: string | null }>(
        `/auth/google/url${params}`
      );
      if (!data.configured || !data.auth_url) {
        onError?.("Google sign-in is not configured on this server yet.");
        setLoading(false);
        return;
      }
      window.location.href = data.auth_url;
    } catch (err) {
      onError?.(err instanceof Error ? err.message : "Could not start Google sign-in");
      setLoading(false);
    }
  };

  return (
    <button
      type="button"
      onClick={handleClick}
      disabled={loading}
      className="w-full flex items-center justify-center gap-3 rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 disabled:opacity-60 px-4 py-2.5 text-sm font-medium text-slate-100 transition"
    >
      <svg className="w-4 h-4 shrink-0" viewBox="0 0 24 24" aria-hidden="true">
        <path
          fill="#4285F4"
          d="M23.49 12.27c0-.79-.07-1.55-.2-2.27H12v4.3h6.44a5.5 5.5 0 0 1-2.39 3.61v3h3.87c2.26-2.08 3.57-5.15 3.57-8.64Z"
        />
        <path
          fill="#34A853"
          d="M12 24c3.24 0 5.95-1.07 7.93-2.91l-3.87-3c-1.07.72-2.44 1.15-4.06 1.15-3.12 0-5.77-2.11-6.71-4.95H1.29v3.1A12 12 0 0 0 12 24Z"
        />
        <path
          fill="#FBBC05"
          d="M5.29 14.29A7.2 7.2 0 0 1 4.91 12c0-.8.14-1.57.38-2.29v-3.1H1.29A12 12 0 0 0 0 12c0 1.94.46 3.77 1.29 5.39l4-3.1Z"
        />
        <path
          fill="#EA4335"
          d="M12 4.77c1.76 0 3.34.61 4.59 1.79l3.44-3.44C17.95 1.19 15.24 0 12 0A12 12 0 0 0 1.29 6.61l4 3.1C6.23 6.88 8.88 4.77 12 4.77Z"
        />
      </svg>
      <span>{loading ? "Connecting to Google..." : label}</span>
    </button>
  );
}
