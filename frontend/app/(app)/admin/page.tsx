"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";

export default function AdminPage() {
  const { user } = useAuth();
  const [msg, setMsg] = useState<string | null>(null);

  const { data: overview, refetch } = useQuery({
    queryKey: ["admin-overview"],
    enabled: user?.role === "admin",
    queryFn: () =>
      apiFetch<{
        total_users: number;
        active_subscriptions: number;
        total_raw_documents: number;
        total_problems: number;
        failed_collection_runs: number;
        sources_total: number;
        sources_enabled: number;
        system_health: { database: { ok: boolean }; redis: { ok: boolean } };
      }>("/admin/overview"),
  });

  if (user?.role !== "admin") {
    return (
      <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-6 text-sm text-red-400">
        Administrator access required.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Administrator Dashboard</h1>
          <p className="text-sm text-slate-500">All administrative actions are recorded in the audit log.</p>
        </div>
        <button
          onClick={async () => {
            setMsg(null);
            try {
              const res = await apiFetch<{ items_stored: number; problems_processed: number }>("/admin/seed-sample", {
                method: "POST",
              });
              setMsg(`Loaded local sample dataset (${res.items_stored} documents, ${res.problems_processed} problems).`);
              refetch();
            } catch (err) {
              setMsg(err instanceof Error ? err.message : "Sample seed failed");
            }
          }}
          className="px-4 py-2 rounded-lg border border-amber-500/40 bg-amber-500/10 text-amber-400 text-xs font-semibold hover:bg-amber-500/20"
        >
          Load Labelled Sample Dataset (Dev Only)
        </button>
      </div>
      {msg && <p className="text-xs text-sky-400">{msg}</p>}

      {overview && (
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            ["Total Users", overview.total_users],
            ["Active Subscriptions", overview.active_subscriptions],
            ["Raw Documents", overview.total_raw_documents],
            ["Detected Problems", overview.total_problems],
            ["Enabled Sources", `${overview.sources_enabled}/${overview.sources_total}`],
            ["Failed Runs", overview.failed_collection_runs],
            ["Database", overview.system_health.database.ok ? "Healthy" : "Down"],
            ["Redis", overview.system_health.redis.ok ? "Healthy" : "Fallback"],
          ].map(([label, val]) => (
            <div key={String(label)} className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
              <div className="text-xs text-slate-500">{label}</div>
              <div className="text-2xl font-bold mt-1">{val}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
