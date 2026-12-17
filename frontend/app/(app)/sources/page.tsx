"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Play } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface SourceItem {
  id: string;
  name: string;
  description: string;
  source_type: string;
  status: string;
  is_enabled: boolean;
  records_collected: number;
  last_successful_collection: string | null;
  last_error: string | null;
}

export default function SourcesPage() {
  const { user } = useAuth();
  const [url, setUrl] = useState("");
  const [msg, setMsg] = useState<string | null>(null);

  const { data, refetch } = useQuery({
    queryKey: ["sources"],
    queryFn: () => apiFetch<{ items: SourceItem[] }>("/sources"),
  });

  const submitUrl = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    if (!url.trim()) return;
    try {
      const res = await apiFetch<{ items_stored: number; problems_extracted: number }>("/sources/submit-url", {
        method: "POST",
        body: JSON.stringify({ url }),
      });
      setUrl("");
      setMsg(`Extracted ${res.items_stored} document(s), ${res.problems_extracted} problem(s).`);
      refetch();
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Submission failed");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Source Collection Engine</h1>
        <p className="text-sm text-slate-500">
          Modular public data adapters with SSRF protection, robots.txt enforcement, and fault isolation.
        </p>
      </div>

      <form onSubmit={submitUrl} className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 flex flex-wrap gap-3">
        <input
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="Submit a public discussion URL (https://...)"
          className="flex-1 min-w-[240px] px-3 py-2 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
        />
        <button className="px-4 py-2 rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 font-semibold text-sm">
          Analyze Public URL
        </button>
      </form>
      {msg && <p className="text-xs text-sky-400">{msg}</p>}

      <div className="grid md:grid-cols-2 gap-4">
        {(data?.items || []).map((s) => (
          <div key={s.id} className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-2">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h2 className="font-semibold text-sm">{s.name}</h2>
                <span className="text-[11px] uppercase text-sky-500 font-medium">{s.source_type}</span>
              </div>
              <span
                className={`px-2 py-0.5 rounded text-xs font-medium ${
                  s.status === "active"
                    ? "bg-emerald-500/15 text-emerald-400"
                    : "bg-amber-500/15 text-amber-400"
                }`}
              >
                {s.status}
              </span>
            </div>
            <p className="text-xs text-slate-500">{s.description}</p>
            <div className="flex items-center justify-between pt-2 text-xs text-slate-500">
              <span>Records collected: {s.records_collected}</span>
              {user?.role === "admin" && (
                <button
                  onClick={async () => {
                    setMsg(`Running ${s.name}...`);
                    try {
                      const res = await apiFetch<{ status: string; items_stored: number }>(`/sources/${s.id}/run`, {
                        method: "POST",
                      });
                      setMsg(`${s.name}: ${res.status} (${res.items_stored} stored)`);
                      refetch();
                    } catch (err) {
                      setMsg(err instanceof Error ? err.message : "Run failed");
                    }
                  }}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-slate-100 dark:bg-slate-800 hover:bg-sky-500 hover:text-slate-950 font-medium"
                >
                  <Play className="w-3 h-3" /> Run now
                </button>
              )}
            </div>
            {s.last_error && <p className="text-[11px] text-amber-400">Last error: {s.last_error}</p>}
          </div>
        ))}
      </div>
    </div>
  );
}
