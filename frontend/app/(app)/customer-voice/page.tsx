"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { ExternalLink } from "lucide-react";
import { apiFetch } from "@/lib/api";

interface VoiceRecord {
  evidence_id: string;
  problem_id: string;
  problem_title: string;
  source_name: string;
  source_url: string;
  excerpt: string;
}

interface CustomerVoiceData {
  total_evidence_records: number;
  sentiment_breakdown: Record<string, number>;
  repeated_complaints: VoiceRecord[];
  requested_features: VoiceRecord[];
  purchasing_motivations_and_wtp: VoiceRecord[];
  existing_workarounds: { problem_id: string; problem_title: string; workaround: string; source_url: string }[];
}

export default function CustomerVoicePage() {
  const { data, isLoading } = useQuery({
    queryKey: ["customer-voice"],
    queryFn: () => apiFetch<CustomerVoiceData>("/analytics/customer-voice"),
  });

  if (isLoading) return <div className="text-sm text-slate-500">Analyzing customer voice...</div>;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Customer Voice Analytics</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Every complaint, feature request, workaround, and willingness-to-pay signal is traceable to source records.
        </p>
      </div>

      <div className="grid sm:grid-cols-4 gap-4">
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <div className="text-xs text-slate-500">Analyzed Evidence</div>
          <div className="text-2xl font-bold mt-1">{data.total_evidence_records}</div>
        </div>
        {Object.entries(data.sentiment_breakdown).map(([k, v]) => (
          <div key={k} className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
            <div className="text-xs text-slate-500 capitalize">{k} Sentiment</div>
            <div className="text-2xl font-bold mt-1">{v}</div>
          </div>
        ))}
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <h2 className="font-semibold">Most Requested Features ({data.requested_features.length})</h2>
          {data.requested_features.map((r) => (
            <div key={r.evidence_id} className="rounded-lg border border-slate-200 dark:border-slate-800 p-3 text-xs">
              <div className="flex justify-between gap-2">
                <span className="font-semibold">{r.problem_title}</span>
                <a href={r.source_url} target="_blank" rel="noopener noreferrer" className="text-sky-500 shrink-0">
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
              </div>
              <p className="mt-1.5 text-slate-500">{r.excerpt}</p>
            </div>
          ))}
        </section>

        <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <h2 className="font-semibold">Willingness-to-Pay Signals ({data.purchasing_motivations_and_wtp.length})</h2>
          {data.purchasing_motivations_and_wtp.map((r) => (
            <div key={r.evidence_id} className="rounded-lg border border-slate-200 dark:border-slate-800 p-3 text-xs">
              <div className="flex justify-between gap-2">
                <span className="font-semibold">{r.problem_title}</span>
                <a href={r.source_url} target="_blank" rel="noopener noreferrer" className="text-sky-500 shrink-0">
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
              </div>
              <p className="mt-1.5 text-slate-500">{r.excerpt}</p>
            </div>
          ))}
        </section>
      </div>
    </div>
  );
}
