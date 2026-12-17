"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AlertTriangle, ArrowUpRight, Database, Sparkles, TrendingUp } from "lucide-react";
import { apiFetch } from "@/lib/api";

interface DashboardData {
  total_problems: number;
  new_problems_this_week: number;
  emerging_opportunities: number;
  saved_opportunities_count: number;
  sample_records_included: number;
  trending_industries: { name: string; slug: string; count: number }[];
  top_opportunities: {
    id: string;
    slug: string;
    title: string;
    industry: string;
    frequency_count: number;
    total_score: number | null;
    score_status: string;
    is_sample_data: boolean;
  }[];
  source_health: { total: number; active: number; degraded: number; records_collected: number };
}

export default function DashboardPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => apiFetch<DashboardData>("/analytics/dashboard"),
  });

  if (isLoading) {
    return (
      <div className="space-y-4 animate-pulse">
        <div className="h-8 w-56 bg-slate-200 dark:bg-slate-800 rounded" />
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 rounded-xl bg-slate-200 dark:bg-slate-800" />
          ))}
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-6 text-sm text-red-400">
        Unable to load dashboard metrics. Ensure the backend API is running.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Market Intelligence Dashboard</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Live statistics computed directly from stored database records.
          </p>
        </div>
        {data.sample_records_included > 0 && (
          <div className="inline-flex items-center gap-2 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-1.5 text-xs text-amber-400">
            <AlertTriangle className="w-4 h-4" />
            Includes {data.sample_records_included} explicitly labelled local sample record(s)
          </div>
        )}
      </div>

      {/* KPI cards */}
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Total Problems Discovered", value: data.total_problems, icon: Sparkles },
          { label: "New This Week", value: data.new_problems_this_week, icon: TrendingUp },
          { label: "Emerging Opportunities", value: data.emerging_opportunities, icon: ArrowUpRight },
          {
            label: "Active Sources",
            value: `${data.source_health.active}/${data.source_health.total}`,
            icon: Database,
          },
        ].map((card) => {
          const Icon = card.icon;
          return (
            <div
              key={card.label}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5"
            >
              <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                <span>{card.label}</span>
                <Icon className="w-4 h-4 text-sky-500" />
              </div>
              <div className="mt-2 text-3xl font-bold">{card.value}</div>
            </div>
          );
        })}
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Trending Industries Chart */}
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
          <h2 className="font-semibold mb-4">Problems by Industry</h2>
          {data.trending_industries.length === 0 ? (
            <p className="text-sm text-slate-500 py-10 text-center">
              No problems collected yet. Run a source in{" "}
              <Link href="/sources" className="text-sky-500 hover:underline">Sources</Link> or load sample data in Admin.
            </p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.trending_industries} layout="vertical" margin={{ left: 20 }}>
                  <XAxis type="number" allowDecimals={false} stroke="#94a3b8" fontSize={12} />
                  <YAxis type="category" dataKey="name" width={140} stroke="#94a3b8" fontSize={11} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#0ea5e9" radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        {/* Top Opportunities */}
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold">Top Opportunity Discoveries</h2>
            <Link href="/discover" className="text-xs text-sky-500 hover:underline">
              View all &rarr;
            </Link>
          </div>
          {data.top_opportunities.length === 0 ? (
            <p className="text-sm text-slate-500 py-10 text-center">No opportunities discovered yet.</p>
          ) : (
            <div className="space-y-3">
              {data.top_opportunities.map((opp) => (
                <Link
                  key={opp.id}
                  href={`/problems/${opp.id}`}
                  className="block rounded-lg border border-slate-200 dark:border-slate-800 p-3 hover:border-sky-500/60 transition"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <p className="text-sm font-medium line-clamp-1">{opp.title}</p>
                      <p className="text-xs text-slate-500 mt-1">
                        {opp.industry} &middot; {opp.frequency_count} evidence record(s)
                        {opp.is_sample_data ? " · Sample" : ""}
                      </p>
                    </div>
                    <span className="shrink-0 rounded-md bg-sky-500/10 text-sky-500 px-2 py-1 text-xs font-semibold">
                      {opp.total_score != null ? `${opp.total_score}/100` : "Needs data"}
                    </span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
