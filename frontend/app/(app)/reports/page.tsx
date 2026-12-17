"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ExternalLink } from "lucide-react";
import { apiFetch } from "@/lib/api";

interface ReportItem {
  id: string;
  slug: string;
  title: string;
  summary: string;
  is_public: boolean;
  view_count: number;
  industry: string;
  evidence_count: number;
  total_score: number | null;
}

export default function ReportsPage() {
  const { data: publicReports, isLoading } = useQuery({
    queryKey: ["public-reports"],
    queryFn: () => apiFetch<{ items: ReportItem[] }>("/reports/public"),
  });

  const { data: digest } = useQuery({
    queryKey: ["weekly-digest"],
    queryFn: () =>
      apiFetch<{ items: { problem_id: string; title: string; industry: string; evidence_count: number }[] }>(
        "/reports/public/weekly-digest"
      ),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Public Opportunity Reports</h1>
        <p className="text-sm text-slate-500">
          SEO-friendly public research pages, shareable cards, and the weekly opportunity digest.
        </p>
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-3">
          <h2 className="font-semibold">Published Community Reports</h2>
          {isLoading ? (
            <p className="text-sm text-slate-500">Loading reports...</p>
          ) : (publicReports?.items || []).length === 0 ? (
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 p-6 text-sm text-slate-500">
              No public reports published yet. Open any opportunity and click &ldquo;Publish Report&rdquo;.
            </div>
          ) : (
            (publicReports?.items || []).map((r) => (
              <div key={r.id} className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <Link href={`/opportunities/${r.slug}`} className="font-semibold hover:text-sky-400">
                      {r.title}
                    </Link>
                    <p className="text-xs text-slate-500 mt-1">
                      {r.industry} &middot; {r.evidence_count} evidence &middot; {r.view_count} views
                    </p>
                  </div>
                  <Link href={`/opportunities/${r.slug}`} className="text-sky-500 text-xs inline-flex items-center gap-1">
                    Open <ExternalLink className="w-3 h-3" />
                  </Link>
                </div>
              </div>
            ))
          )}
        </div>

        <aside className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <h2 className="font-semibold">Weekly Opportunity Digest</h2>
          {(digest?.items || []).map((d) => (
            <Link
              key={d.problem_id}
              href={`/problems/${d.problem_id}`}
              className="block rounded-lg border border-slate-200 dark:border-slate-800 p-3 hover:border-sky-500/60"
            >
              <p className="text-xs font-medium line-clamp-2">{d.title}</p>
              <p className="text-[11px] text-slate-500 mt-1">
                {d.industry} &middot; {d.evidence_count} evidence
              </p>
            </Link>
          ))}
        </aside>
      </div>
    </div>
  );
}
