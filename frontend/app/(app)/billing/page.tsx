"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface PlanItem {
  id: string;
  slug: string;
  name: string;
  price_monthly_cents: number;
  currency: string;
  entitlements: Record<string, unknown>;
}

export default function BillingPage() {
  const { user } = useAuth();
  const [msg, setMsg] = useState<string | null>(null);

  const { data: plansData } = useQuery({
    queryKey: ["plans"],
    queryFn: () => apiFetch<{ billing_mode: string; items: PlanItem[] }>("/billing/plans"),
  });

  const { data: sub, refetch } = useQuery({
    queryKey: ["subscription"],
    enabled: !!user,
    queryFn: () =>
      apiFetch<{ plan_slug: string; plan_name: string; status: string; is_development_mode: boolean }>(
        "/billing/subscription"
      ),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Subscription &amp; Billing</h1>
          <p className="text-sm text-slate-500">
            Provider-agnostic subscription architecture with configurable plan entitlements.
          </p>
        </div>
        {plansData?.billing_mode === "development" && (
          <span className="px-3 py-1 rounded-full text-xs font-medium bg-amber-500/15 text-amber-400">
            Local Development Billing Mode (No Real Payments Processed)
          </span>
        )}
      </div>

      {sub && (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 text-sm">
          Current Plan: <strong>{sub.plan_name}</strong> ({sub.status})
        </div>
      )}
      {msg && <p className="text-xs text-sky-400">{msg}</p>}

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {(plansData?.items || []).map((p) => {
          const isCurrent = sub?.plan_slug === p.slug;
          return (
            <div key={p.id} className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 flex flex-col">
              <h2 className="font-semibold text-lg">{p.name}</h2>
              <div className="mt-2 text-2xl font-bold text-sky-500">
                ${(p.price_monthly_cents / 100).toFixed(0)}
                <span className="text-xs font-normal text-slate-500">/mo</span>
              </div>
              <ul className="mt-4 space-y-1 text-xs text-slate-500 flex-1">
                <li>Max watchlists: {String(p.entitlements.max_watchlists)}</li>
                <li>Validation projects: {String(p.entitlements.max_validation_projects)}</li>
                <li>PDF/MD export: {p.entitlements.can_export_reports ? "Included" : "No"}</li>
                <li>API access: {p.entitlements.api_access ? "Included" : "No"}</li>
              </ul>
              <button
                disabled={!user || isCurrent}
                onClick={async () => {
                  setMsg(null);
                  try {
                    const res = await apiFetch<{
                      requires_checkout?: boolean;
                      checkout_url?: string | null;
                    }>("/billing/change-plan", {
                      method: "POST",
                      body: JSON.stringify({ plan_slug: p.slug }),
                    });
                    if (res.requires_checkout && res.checkout_url) {
                      setMsg("Redirecting to secure checkout...");
                      window.location.href = res.checkout_url;
                      return;
                    }
                    setMsg(`Switched plan to ${p.name}.`);
                    refetch();
                  } catch (err) {
                    setMsg(err instanceof Error ? err.message : "Plan change failed");
                  }
                }}
                className="mt-5 w-full py-2 rounded-lg text-xs font-semibold border border-slate-300 dark:border-slate-700 hover:border-sky-500 disabled:opacity-50"
              >
                {isCurrent ? "Current Plan" : `Switch to ${p.name}`}
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
}
