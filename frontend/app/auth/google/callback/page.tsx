"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Radar } from "lucide-react";
import { useAuth } from "@/lib/auth";

function GoogleCallbackInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { completeGoogleLogin } = useAuth();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const oauthError = searchParams.get("error");
    if (oauthError) {
      setError(`Google sign-in was cancelled or denied (${oauthError}).`);
      return;
    }

    const code = searchParams.get("code");
    const state = searchParams.get("state");
    if (!code || !state) {
      setError("Missing Google authorization parameters.");
      return;
    }

    const redirectUri = `${window.location.origin}/auth/google/callback`;
    completeGoogleLogin(code, state, redirectUri)
      .then(() => {
        router.replace("/dashboard");
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Google sign-in failed.");
      });
  }, [completeGoogleLogin, router, searchParams]);

  return (
    <div className="min-h-screen flex items-center justify-center p-4 bg-slate-950 text-slate-100">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-8 text-center">
        <div className="flex items-center justify-center gap-2 mb-6">
          <Radar className="w-6 h-6 text-sky-400" />
          <span className="font-bold text-xl">SignalHunt</span>
        </div>
        {error ? (
          <>
            <h1 className="text-xl font-bold text-red-300">Sign-in could not be completed</h1>
            <p className="text-sm text-slate-400 mt-2">{error}</p>
            <Link
              href="/login"
              className="mt-6 inline-block rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 font-semibold px-4 py-2 text-sm"
            >
              Back to Sign in
            </Link>
          </>
        ) : (
          <>
            <h1 className="text-xl font-bold">Signing you in with Google...</h1>
            <p className="text-sm text-slate-400 mt-2">Please wait while we verify your account.</p>
          </>
        )}
      </div>
    </div>
  );
}

export default function GoogleCallbackPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen flex items-center justify-center bg-slate-950 text-slate-300 text-sm">
          Completing sign-in...
        </div>
      }
    >
      <GoogleCallbackInner />
    </Suspense>
  );
}
