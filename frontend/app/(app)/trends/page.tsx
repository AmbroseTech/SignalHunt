"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiFetch } from "@/lib/api";

interface TrendItem {
  problem_id: string;
  slug: string;
  title: string;
  industry: string;
  mention_count: number;
  previous_mention_count: number;
  growth_pct: number | null;
  trend_status: string;
  has_sufficient_history: boolean;
}

export default function TrendsPage() {
  const [windowLabel, setWindowLabel] = useState("30d");

  const { data, isLoading } = useQuery({
    queryKey: ["trends", windowLabel],
    queryFn: () => apiFetch<{ window: string; items: TrendItem[] }>(`/trends?window=${windowLabel}`),
  });

  const items = data?.items || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Trend Radar</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Velocity calculations derived strictly from stored observation timestamps.
          </p>
        </div>
        <div className="flex items-center gap-1 rounded-lg border border-slate-200 dark:border-slate-800 p-1">
          {["24h", "7d", "30d", "90d", "all"].map((w) => (
            <button
              key={w}
              onClick={() => setWindowLabel(w)}
              className={`px-3 py-1.5 rounded-md text-xs font-medium ${
                windowLabel === w ? "bg-sky-500 text-slate-950" : "text-slate-500 hover:text-slate-900 dark:hover:text-white"
              }`}
            >
              {w}
            </button>
          ))}
        </div>
      </div>

      {items.length > 0 && (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
          <h2 className="text-sm font-semibold mb-4">Observed Mentions ({windowLabel})</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={items.slice(0, 8)}>
                <XAxis dataKey="industry" stroke="#94a3b8" fontSize={11} />
                <YAxis allowDecimals={false} stroke="#94a3b8" fontSize={11} />
                <Tooltip />
                <Bar dataKey="mention_count" name="Current window" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
                <Bar dataKey="previous_mention_count" name="Previous window" fill="#64748b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {isLoading ? (
        <div className="text-sm text-slate-500">Calculating trends...</div>
      ) : (
        <div className="space-y-3">
          {items.map((t) => (
            <Link
              key={t.problem_id}
              href={`/problems/${t.problem_id}`}
              className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 hover:border-sky-500/60"
            >
              <div className="min-w-0 max-w-2xl">
                <p className="font-medium text-sm">{t.title}</p>
                <p className="text-xs text-slate-500 mt-1">
                  {t.industry} &middot; Current: {t.mention_count} &middot; Previous: {t.previous_mention_count}
                </p>
              </div>
              <div className="flex items-center gap-3">
                <span
                  className={`px-2.5 py-1 rounded-full text-xs font-medium ${
                    t.trend_status === "emerging" || t.trend_status === "rising"
                      ? "bg-emerald-500/15 text-emerald-400"
                      : t.trend_status === "insufficient_history"
                      ? "bg-amber-500/15 text-amber-400"
                      : "bg-slate-500/15 text-slate-400"
                  }`}
                >
                  {t.trend_status.replace(/_/g, " ")}
                </span>
                <span className="text-sm font-semibold w-16 text-right">
                  {t.growth_pct != null ? `${t.growth_pct > 0 ? "+" : ""}${t.growth_pct}%` : "—"}
                </span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
