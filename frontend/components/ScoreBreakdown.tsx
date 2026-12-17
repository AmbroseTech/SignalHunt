"use client";

import React from "react";
import type { OpportunityScore } from "@/lib/types";

export function ScoreBreakdown({ score }: { score: OpportunityScore | null }) {
  if (!score) {
    return (
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 p-4 text-sm text-slate-500">
        No score computed yet.
      </div>
    );
  }

  if (score.status === "insufficient_data" || score.total_score === null) {
    return (
      <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-5">
        <div className="flex items-center justify-between">
          <span className="text-sm font-semibold text-amber-500 uppercase tracking-wide">
            Insufficient Data
          </span>
          <span className="text-xs text-slate-500">Score not fabricated</span>
        </div>
        <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
          {score.insufficient_data_reason || score.explanation}
        </p>
      </div>
    );
  }

  const entries = Object.entries(score.dimensions || {});

  return (
    <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
      <div className="flex items-baseline justify-between gap-4 border-b border-slate-200 dark:border-slate-800 pb-4">
        <div>
          <h3 className="text-base font-semibold">Transparent Opportunity Score</h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">{score.explanation}</p>
        </div>
        <div className="text-3xl font-bold text-sky-500 shrink-0">
          {score.total_score.toFixed(1)}
          <span className="text-sm font-normal text-slate-500">/100</span>
        </div>
      </div>
      <div className="mt-4 space-y-3">
        {entries.map(([key, dim]) => (
          <div key={key} className="space-y-1">
            <div className="flex items-center justify-between text-xs">
              <span className="font-medium capitalize">{key.replace(/_/g, " ")}</span>
              <span className="text-slate-500 dark:text-slate-400">
                {dim.score}/100 &times; {(dim.weight * 100).toFixed(0)}% ={" "}
                <strong className="text-slate-900 dark:text-slate-100">{dim.contribution}</strong>
              </span>
            </div>
            <div className="h-2 w-full rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
              <div
                className="h-full rounded-full bg-sky-500"
                style={{ width: `${Math.min(100, Math.max(0, dim.score))}%` }}
              />
            </div>
            <p className="text-[11px] text-slate-500 dark:text-slate-400">{dim.rationale}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
