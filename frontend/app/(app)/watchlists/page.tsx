"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";

export default function WatchlistsPage() {
  const { user } = useAuth();
  const [name, setName] = useState("");
  const [keywords, setKeywords] = useState("");
  const [msg, setMsg] = useState<string | null>(null);

  const { data: watchlists, refetch } = useQuery({
    queryKey: ["watchlists"],
    enabled: !!user,
    queryFn: () =>
      apiFetch<{
        items: {
          id: string;
          name: string;
          description: string;
          followed_keywords: string[];
          items: { problem_id: string; title: string; total_score: number | null }[];
        }[];
      }>("/watchlists"),
  });

  const { data: saved } = useQuery({
    queryKey: ["saved-opportunities"],
    enabled: !!user,
    queryFn: () =>
      apiFetch<{
        items: { id: string; problem_id: string; title: string; industry: string; total_score: number | null }[];
      }>("/saved-opportunities"),
  });

  if (!user) {
    return (
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 p-8 text-center">
        <p className="text-sm text-slate-500">Sign in to manage watchlists and saved opportunities.</p>
        <Link href="/login" className="inline-block mt-4 text-sky-500 font-medium text-sm hover:underline">
          Sign in &rarr;
        </Link>
      </div>
    );
  }

  const onCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    if (!name.trim()) return;
    try {
      await apiFetch("/watchlists", {
        method: "POST",
        body: JSON.stringify({
          name,
          followed_keywords: keywords.split(",").map((k) => k.trim()).filter(Boolean),
        }),
      });
      setName("");
      setKeywords("");
      refetch();
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Could not create watchlist");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Opportunity Watchlists</h1>
        <p className="text-sm text-slate-500">Track custom niches, keywords, and saved opportunities.</p>
      </div>

      <form onSubmit={onCreate} className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 grid sm:grid-cols-3 gap-3">
        <input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Watchlist name (e.g., DevTools CI/CD)"
          className="px-3 py-2 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
        />
        <input
          value={keywords}
          onChange={(e) => setKeywords(e.target.value)}
          placeholder="Keywords (comma-separated)"
          className="px-3 py-2 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
        />
        <button className="rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 font-semibold text-sm py-2">
          Create Watchlist
        </button>
      </form>
      {msg && <p className="text-xs text-red-400">{msg}</p>}

      <div className="grid lg:grid-cols-2 gap-6">
        <section className="space-y-3">
          <h2 className="font-semibold">Your Watchlists</h2>
          {(watchlists?.items || []).map((wl) => (
            <div key={wl.id} className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
              <div className="flex items-center justify-between">
                <h3 className="font-semibold">{wl.name}</h3>
                <button
                  onClick={async () => {
                    await apiFetch(`/watchlists/${wl.id}`, { method: "DELETE" });
                    refetch();
                  }}
                  aria-label="Delete watchlist"
                  className="text-slate-400 hover:text-red-400"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
              {wl.followed_keywords.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {wl.followed_keywords.map((kw) => (
                    <span key={kw} className="text-[11px] px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800">
                      {kw}
                    </span>
                  ))}
                </div>
              )}
              <p className="mt-2 text-xs text-slate-500">{wl.items.length} tracked opportunity(ies)</p>
            </div>
          ))}
        </section>

        <section className="space-y-3">
          <h2 className="font-semibold">Saved Opportunities</h2>
          {(saved?.items || []).length === 0 ? (
            <p className="text-sm text-slate-500">No saved opportunities yet.</p>
          ) : (
            (saved?.items || []).map((s) => (
              <Link
                key={s.id}
                href={`/problems/${s.problem_id}`}
                className="block rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 hover:border-sky-500/60"
              >
                <div className="flex justify-between gap-2">
                  <span className="font-medium text-sm">{s.title}</span>
                  <span className="text-xs font-semibold text-sky-500">
                    {s.total_score != null ? `${s.total_score}/100` : "N/A"}
                  </span>
                </div>
                <p className="text-xs text-slate-500 mt-1">{s.industry}</p>
              </Link>
            ))
          )}
        </section>
      </div>
    </div>
  );
}
