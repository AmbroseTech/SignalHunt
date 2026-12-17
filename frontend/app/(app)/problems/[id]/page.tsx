"use client";

import React, { useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Bookmark, Download, ExternalLink, FlaskConical, Globe, RefreshCw } from "lucide-react";
import { API_BASE, apiFetch } from "@/lib/api";
import { ScoreBreakdown } from "@/components/ScoreBreakdown";
import type { EvidenceRecord, OpportunityAnalysis, ProblemSummary } from "@/lib/types";

interface OpportunityDetail {
  problem: ProblemSummary;
  analysis: OpportunityAnalysis | null;
  evidence: EvidenceRecord[];
  competitors: {
    id: string;
    name: string;
    website: string | null;
    public_pricing: string;
    complaint_summary: string;
    missing_capabilities: string[];
  }[];
}

export default function ProblemDetailPage() {
  const params = useParams();
  const router = useRouter();
  const id = String(params.id);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const { data, isLoading, refetch } = useQuery({
    queryKey: ["opportunity", id],
    queryFn: () => apiFetch<OpportunityDetail>(`/opportunities/${id}`),
  });

  const handleAction = async (fn: () => Promise<void>, successText: string) => {
    setStatusMsg(null);
    try {
      await fn();
      setStatusMsg(successText);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Action failed (sign in required)");
    }
  };

  if (isLoading) return <div className="p-6 text-sm text-slate-500">Loading opportunity...</div>;
  if (!data) return <div className="p-6 text-sm text-red-400">Opportunity not found.</div>;

  const { problem, analysis, evidence, competitors } = data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="max-w-3xl">
          <div className="flex flex-wrap items-center gap-2 text-xs text-sky-500 font-medium">
            <span>{problem.industry?.name || "General"}</span>
            <span>&middot;</span>
            <span>{problem.category?.name || "General"}</span>
            <span>&middot;</span>
            <span>{evidence.length} evidence record(s)</span>
            {problem.is_sample_data && (
              <span className="px-2 py-0.5 rounded bg-amber-500/20 text-amber-400">Sample Data</span>
            )}
          </div>
          <h1 className="mt-2 text-2xl font-bold">{problem.title}</h1>
          <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
            Affected segment: <strong className="text-slate-800 dark:text-slate-200">{problem.affected_segment}</strong>
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            onClick={() =>
              handleAction(
                () => apiFetch("/saved-opportunities", { method: "POST", body: JSON.stringify({ problem_id: problem.id }) }),
                "Saved to your opportunities."
              )
            }
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 text-xs font-medium hover:border-sky-500"
          >
            <Bookmark className="w-3.5 h-3.5" /> Save
          </button>
          <button
            onClick={() =>
              handleAction(async () => {
                await apiFetch("/validation/projects", { method: "POST", body: JSON.stringify({ problem_id: problem.id }) });
                router.push("/validation");
              }, "Created validation project.")
            }
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 text-xs font-medium hover:border-sky-500"
          >
            <FlaskConical className="w-3.5 h-3.5" /> Validate
          </button>
          <button
            onClick={() =>
              handleAction(async () => {
                const rep = await apiFetch<{ slug: string }>("/reports", {
                  method: "POST",
                  body: JSON.stringify({ problem_id: problem.id, is_public: true }),
                });
                router.push(`/opportunities/${rep.slug}`);
              }, "Published public report.")
            }
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-sky-500 text-slate-950 text-xs font-semibold hover:bg-sky-400"
          >
            <Globe className="w-3.5 h-3.5" /> Publish Report
          </button>
          <button
            onClick={() =>
              handleAction(async () => {
                await apiFetch(`/opportunities/${problem.id}/analyze`, { method: "POST", body: JSON.stringify({}) });
                await refetch();
              }, "Re-analyzed opportunity.")
            }
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 text-xs font-medium"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Re-analyze
          </button>
          <a
            href={`${API_BASE}/opportunities/${problem.id}/report?format=markdown`}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 text-xs font-medium"
          >
            <Download className="w-3.5 h-3.5" /> MD
          </a>
          <a
            href={`${API_BASE}/opportunities/${problem.id}/report?format=pdf`}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 text-xs font-medium"
          >
            <Download className="w-3.5 h-3.5" /> PDF
          </a>
        </div>
      </div>

      {statusMsg && (
        <div className="rounded-lg border border-sky-500/40 bg-sky-500/10 px-4 py-2.5 text-xs text-sky-400">
          {statusMsg}
        </div>
      )}

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          {/* Opportunity Analysis */}
          {analysis && (
            <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold">Opportunity Analysis</h2>
                <span className="text-[11px] px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-500">
                  Method: {analysis.generation_method}
                </span>
              </div>
              <p className="text-sm text-slate-600 dark:text-slate-300">{analysis.executive_summary}</p>
              <div className="grid sm:grid-cols-2 gap-4 text-sm">
                <div className="rounded-lg bg-slate-50 dark:bg-slate-950 p-4">
                  <h3 className="font-semibold text-xs uppercase text-slate-500">Existing Workarounds</h3>
                  <p className="mt-1.5 text-slate-700 dark:text-slate-300">{analysis.current_workarounds}</p>
                </div>
                <div className="rounded-lg bg-slate-50 dark:bg-slate-950 p-4">
                  <h3 className="font-semibold text-xs uppercase text-slate-500">Smallest Viable Solution (Hypothesis)</h3>
                  <p className="mt-1.5 text-slate-700 dark:text-slate-300">{analysis.smallest_viable_solution}</p>
                </div>
              </div>
              <div>
                <h3 className="font-semibold text-sm">Potential Product Directions (Hypotheses)</h3>
                <ul className="mt-2 list-disc list-inside text-sm text-slate-600 dark:text-slate-300 space-y-1">
                  {analysis.potential_products.map((p, i) => <li key={i}>{p}</li>)}
                </ul>
              </div>
              <div>
                <h3 className="font-semibold text-sm">Validation Strategy</h3>
                <ul className="mt-2 list-disc list-inside text-sm text-slate-600 dark:text-slate-300 space-y-1">
                  {analysis.validation_strategy.map((v, i) => <li key={i}>{v}</li>)}
                </ul>
              </div>
              <p className="text-xs text-slate-500 border-t border-slate-200 dark:border-slate-800 pt-3">
                {analysis.epistemic_notice}
              </p>
            </section>
          )}

          {/* Linked Evidence */}
          <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-3">
            <h2 className="text-lg font-semibold">Observed Supporting Evidence ({evidence.length})</h2>
            {evidence.map((ev, idx) => (
              <div key={ev.id || idx} className="rounded-lg border border-slate-200 dark:border-slate-800 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
                  <span className="font-medium text-slate-700 dark:text-slate-300">{ev.source_name}</span>
                  <a
                    href={ev.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-sky-500 hover:underline"
                  >
                    Original source <ExternalLink className="w-3 h-3" />
                  </a>
                </div>
                <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{ev.excerpt}</p>
              </div>
            ))}
          </section>
        </div>

        {/* Right column: Score + Competitors */}
        <div className="space-y-6">
          <ScoreBreakdown score={problem.opportunity_score} />

          <section className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
            <h3 className="font-semibold text-base">Mentioned Existing Solutions</h3>
            {competitors.length === 0 ? (
              <p className="mt-2 text-xs text-slate-500">No existing competitors named in observed evidence yet.</p>
            ) : (
              <div className="mt-3 space-y-3">
                {competitors.map((c) => (
                  <div key={c.id} className="rounded-lg border border-slate-200 dark:border-slate-800 p-3 text-xs">
                    <div className="font-semibold text-sm">{c.name}</div>
                    <div className="text-slate-500 mt-1">Pricing: {c.public_pricing}</div>
                    {c.complaint_summary && <p className="mt-1.5 text-slate-600 dark:text-slate-300">{c.complaint_summary}</p>}
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
