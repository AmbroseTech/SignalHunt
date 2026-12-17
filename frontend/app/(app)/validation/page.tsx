"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface ValidationProject {
  id: string;
  problem_id: string;
  title: string;
  status: string;
  hypotheses: {
    notice: string;
    interview_questions: string[];
    mvp_features: string[];
    pricing_hypotheses: string[];
  };
  observed_outcomes: {
    interviews_total: number;
    positive_interviews: number;
    negative_interviews: number;
    signups_count: number;
    waitlist_count: number;
  };
}

export default function ValidationLabPage() {
  const { user } = useAuth();
  const [roleText, setRoleText] = useState("");
  const [outcome, setOutcome] = useState("positive");
  const [notes, setNotes] = useState("");

  const { data, refetch } = useQuery({
    queryKey: ["validation-projects"],
    enabled: !!user,
    queryFn: () => apiFetch<{ items: ValidationProject[] }>("/validation/projects"),
  });

  if (!user) {
    return (
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 p-8 text-center">
        <p className="text-sm text-slate-500">Sign in to use the Opportunity Validation Lab.</p>
        <Link href="/login" className="inline-block mt-4 text-sky-500 font-medium text-sm hover:underline">
          Sign in &rarr;
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Opportunity Validation Lab</h1>
        <p className="text-sm text-slate-500">
          Explicitly separates generated validation hypotheses from real-world customer interviews and signups.
        </p>
      </div>

      {(data?.items || []).length === 0 ? (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 p-8 text-center text-sm text-slate-500">
          No validation projects yet. Open any opportunity in{" "}
          <Link href="/discover" className="text-sky-500 hover:underline">Discover</Link> and click &ldquo;Validate&rdquo;.
        </div>
      ) : (
        <div className="space-y-6">
          {(data?.items || []).map((proj) => (
            <div key={proj.id} className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-lg font-semibold">{proj.title}</h2>
                <span className="px-2.5 py-1 rounded-full text-xs font-medium bg-sky-500/15 text-sky-400 uppercase">
                  {proj.status}
                </span>
              </div>

              <div className="grid sm:grid-cols-4 gap-3 text-center">
                <div className="rounded-lg bg-slate-50 dark:bg-slate-950 p-3">
                  <div className="text-xs text-slate-500">Interviews</div>
                  <div className="text-xl font-bold">{proj.observed_outcomes.interviews_total}</div>
                </div>
                <div className="rounded-lg bg-slate-50 dark:bg-slate-950 p-3">
                  <div className="text-xs text-slate-500">Positive</div>
                  <div className="text-xl font-bold text-emerald-400">{proj.observed_outcomes.positive_interviews}</div>
                </div>
                <div className="rounded-lg bg-slate-50 dark:bg-slate-950 p-3">
                  <div className="text-xs text-slate-500">Negative</div>
                  <div className="text-xl font-bold text-red-400">{proj.observed_outcomes.negative_interviews}</div>
                </div>
                <div className="rounded-lg bg-slate-50 dark:bg-slate-950 p-3">
                  <div className="text-xs text-slate-500">Signups</div>
                  <div className="text-xl font-bold text-sky-400">{proj.observed_outcomes.signups_count}</div>
                </div>
              </div>

              <div className="rounded-lg border border-amber-500/30 bg-amber-500/5 p-4 text-xs space-y-2">
                <p className="font-semibold text-amber-400">{proj.hypotheses.notice}</p>
                <p className="font-medium text-slate-300">Suggested Customer Interview Questions:</p>
                <ul className="list-disc list-inside text-slate-400 space-y-1">
                  {proj.hypotheses.interview_questions.map((q, i) => <li key={i}>{q}</li>)}
                </ul>
              </div>

              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  if (!roleText.trim()) return;
                  await apiFetch(`/validation/projects/${proj.id}/interviews`, {
                    method: "POST",
                    body: JSON.stringify({ interviewee_role: roleText, outcome, notes }),
                  });
                  setRoleText("");
                  setNotes("");
                  refetch();
                }}
                className="grid sm:grid-cols-4 gap-2 pt-2 border-t border-slate-200 dark:border-slate-800"
              >
                <input
                  value={roleText}
                  onChange={(e) => setRoleText(e.target.value)}
                  placeholder="Interviewee role"
                  className="px-3 py-2 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
                />
                <select
                  value={outcome}
                  onChange={(e) => setOutcome(e.target.value)}
                  className="px-3 py-2 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
                >
                  <option value="positive">Positive</option>
                  <option value="neutral">Neutral</option>
                  <option value="negative">Negative</option>
                </select>
                <input
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Observed evidence notes"
                  className="px-3 py-2 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
                />
                <button className="rounded-lg bg-sky-500 text-slate-950 font-semibold text-xs py-2">
                  Log Real Interview
                </button>
              </form>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
