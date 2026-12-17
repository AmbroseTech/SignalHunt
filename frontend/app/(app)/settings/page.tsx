"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";

export default function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [bio, setBio] = useState(user?.profile?.bio || "");
  const [company, setCompany] = useState(user?.profile?.company || "");
  const [msg, setMsg] = useState<string | null>(null);

  const { data: referral } = useQuery({
    queryKey: ["referral-code"],
    enabled: !!user,
    queryFn: () =>
      apiFetch<{ code: string; referral_url: string; uses_count: number; conversions_count: number }>(
        "/referrals/code"
      ),
  });

  if (!user) {
    return (
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 p-8 text-center text-sm text-slate-500">
        Sign in to manage settings. <Link href="/login" className="text-sky-500 hover:underline">Sign in</Link>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-2xl">
      <h1 className="text-2xl font-bold">Profile &amp; Settings</h1>

      <form
        onSubmit={async (e) => {
          e.preventDefault();
          await apiFetch("/auth/profile", {
            method: "PUT",
            body: JSON.stringify({ full_name: fullName, bio, company }),
          });
          await refreshUser();
          setMsg("Profile updated.");
        }}
        className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4"
      >
        <div>
          <label className="block text-xs font-medium mb-1">Full Name</label>
          <input
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            className="w-full px-3 py-2 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
          />
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Company</label>
          <input
            value={company}
            onChange={(e) => setCompany(e.target.value)}
            className="w-full px-3 py-2 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
          />
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Bio</label>
          <textarea
            value={bio}
            onChange={(e) => setBio(e.target.value)}
            rows={3}
            className="w-full px-3 py-2 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
          />
        </div>
        <button className="px-4 py-2 rounded-lg bg-sky-500 text-slate-950 font-semibold text-sm">
          Save Changes
        </button>
        {msg && <p className="text-xs text-sky-400">{msg}</p>}
      </form>

      {referral && (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-2">
          <h2 className="font-semibold">Referral Link</h2>
          <p className="text-xs text-slate-500">Share SignalHunt and track verified signups.</p>
          <code className="block p-3 rounded-lg bg-slate-100 dark:bg-slate-950 text-xs break-all">
            {referral.referral_url}
          </code>
          <p className="text-xs text-slate-500">
            Code: <strong>{referral.code}</strong> &middot; Signups: {referral.uses_count}
          </p>
        </div>
      )}
    </div>
  );
}
