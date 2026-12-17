"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { ProblemSummary } from "@/lib/types";

export default function DiscoverPage() {
  const [q, setQ] = useState("");
  const [industry, setIndustry] = useState("");
  const [category, setCategory] = useState("");
  const [sentiment, setSentiment] = useState("");
  const [wtp, setWtp] = useState("");
  const [sortBy, setSortBy] = useState("score");

  const { data: industries } = useQuery({
    queryKey: ["industries"],
    queryFn: () => apiFetch<{ id: string; slug: string; name: string }[]>("/industries"),
  });

  const { data: categories } = useQuery({
    queryKey: ["categories"],
    queryFn: () => apiFetch<{ id: string; slug: string; name: string }[]>("/categories"),
  });

  const params = new URLSearchParams();
  if (q) params.set("q", q);
  if (industry) params.set("industry", industry);
  if (category) params.set("category", category);
  if (sentiment) params.set("sentiment", sentiment);
  if (wtp) params.set("wtp", wtp);
  params.set("sort_by", sortBy);

  const { data, isLoading } = useQuery({
    queryKey: ["discover", q, industry, category, sentiment, wtp, sortBy],
    queryFn: () =>
      apiFetch<{ items: ProblemSummary[]; total: number }>(`/discover?${params.toString()}`),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Discovery Engine</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Search and filter real problems extracted from public discussions.
        </p>
      </div>

      {/* Filters */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 grid sm:grid-cols-2 lg:grid-cols-6 gap-3">
        <div className="lg:col-span-2 relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search problems, tools, frustrations..."
            className="w-full pl-9 pr-3 py-2 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 focus:outline-none focus:border-sky-500"
          />
        </div>
        <select
          value={industry}
          onChange={(e) => setIndustry(e.target.value)}
          className="px-3 py-2 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
        >
          <option value="">All industries</option>
          {(industries || []).map((i) => (
            <option key={i.id} value={i.slug}>{i.name}</option>
          ))}
        </select>
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="px-3 py-2 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
        >
          <option value="">All categories</option>
          {(categories || []).map((c) => (
            <option key={c.id} value={c.slug}>{c.name}</option>
          ))}
        </select>
        <select
          value={wtp}
          onChange={(e) => setWtp(e.target.value)}
          className="px-3 py-2 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
        >
          <option value="">Any WTP signal</option>
          <option value="observed">WTP Observed</option>
          <option value="none_observed">No WTP Observed</option>
        </select>
        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value)}
          className="px-3 py-2 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
        >
          <option value="score">Sort: Opportunity Score</option>
          <option value="frequency">Sort: Frequency</option>
          <option value="severity">Sort: Severity</option>
          <option value="growth">Sort: Growth</option>
          <option value="recent">Sort: Most Recent</option>
        </select>
      </div>

      <div className="flex items-center justify-between text-xs text-slate-500">
        <span>{data ? `${data.total} problem(s) found` : "Loading..."}</span>
        <div className="flex items-center gap-2">
          <span>Sentiment:</span>
          {["", "negative", "mixed", "positive"].map((s) => (
            <button
              key={s || "all"}
              onClick={() => setSentiment(s)}
              className={`px-2 py-1 rounded ${
                sentiment === s ? "bg-sky-500 text-slate-950 font-medium" : "hover:bg-slate-200 dark:hover:bg-slate-800"
              }`}
            >
              {s || "All"}
            </button>
          ))}
        </div>
      </div>

      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-28 rounded-xl bg-slate-200 dark:bg-slate-800 animate-pulse" />
          ))}
        </div>
      ) : (data?.items || []).length === 0 ? (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 p-10 text-center text-sm text-slate-500">
          No problems match your filters. Try broadening your search or collecting from a source.
        </div>
      ) : (
        <div className="space-y-3">
          {(data?.items || []).map((p) => (
            <Link
              key={p.id}
              href={`/problems/${p.id}`}
              className="block rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 hover:border-sky-500/60 transition"
            >
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div className="space-y-1.5 max-w-3xl">
                  <div className="flex flex-wrap items-center gap-2 text-xs">
                    <span className="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                      {p.industry?.name || "General"}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                      {p.category?.name || "General"}
                    </span>
                    {p.willingness_to_pay_signal === "observed" && (
                      <span className="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-400">
                        WTP Signal
                      </span>
                    )}
                    {p.is_sample_data && (
                      <span className="px-2 py-0.5 rounded bg-amber-500/15 text-amber-400">Sample Data</span>
                    )}
                  </div>
                  <h2 className="text-base font-semibold">{p.title}</h2>
                  <p className="text-sm text-slate-600 dark:text-slate-400 line-clamp-2">{p.main_frustration}</p>
                  <div className="flex flex-wrap gap-4 text-xs text-slate-500 pt-1">
                    <span>Segment: {p.affected_segment}</span>
                    <span>Evidence: {p.frequency_count}</span>
                    <span>Severity: {p.severity_score}/100</span>
                  </div>
                </div>
                <div className="text-right shrink-0">
                  <div className="text-xs text-slate-500">Opportunity Score</div>
                  <div className="text-2xl font-bold text-sky-500">
                    {p.opportunity_score?.total_score != null
                      ? `${p.opportunity_score.total_score}`
                      : "N/A"}
                  </div>
                  <div className="text-[11px] text-slate-500">
                    {p.opportunity_score?.status === "insufficient_data" ? "Insufficient data" : "/ 100"}
                  </div>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
