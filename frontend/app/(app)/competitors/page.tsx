"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";

interface CompetitorItem {
  id: string;
  name: string;
  website: string | null;
  positioning: string;
  target_customers: string;
  public_pricing: string;
  linked_problems_count: number;
  common_complaints: string[];
  missing_capabilities: string[];
}

export default function CompetitorsPage() {
  const [name, setName] = useState("");
  const [website, setWebsite] = useState("");
  const [pricing, setPricing] = useState("");
  const [msg, setMsg] = useState<string | null>(null);

  const { data, isLoading, refetch } = useQuery({
    queryKey: ["competitors"],
    queryFn: () => apiFetch<{ items: CompetitorItem[] }>("/competitors"),
  });

  const onAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    if (!name.trim()) return;
    try {
      await apiFetch("/competitors", {
        method: "POST",
        body: JSON.stringify({
          name,
          website: website || null,
          public_pricing: pricing || "Unavailable (unverified)",
        }),
      });
      setName("");
      setWebsite("");
      setPricing("");
      setMsg("Competitor added.");
      refetch();
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Failed (sign in required)");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Competitor &amp; Solution Intelligence</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Existing solutions referenced in problem evidence. Unverified pricing and positioning are explicitly marked unavailable.
        </p>
      </div>

      <form
        onSubmit={onAdd}
        className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 grid sm:grid-cols-4 gap-3"
      >
        <input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Competitor name"
          className="px-3 py-2 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
        />
        <input
          value={website}
          onChange={(e) => setWebsite(e.target.value)}
          placeholder="Website (optional)"
          className="px-3 py-2 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
        />
        <input
          value={pricing}
          onChange={(e) => setPricing(e.target.value)}
          placeholder="Verified public pricing (optional)"
          className="px-3 py-2 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
        />
        <button className="rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 font-semibold text-sm py-2">
          Add Competitor
        </button>
      </form>
      {msg && <p className="text-xs text-sky-400">{msg}</p>}

      {isLoading ? (
        <div className="text-sm text-slate-500">Loading competitors...</div>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
          <table className="w-full text-sm text-left">
            <thead className="border-b border-slate-200 dark:border-slate-800 text-xs uppercase text-slate-500">
              <tr>
                <th className="p-3">Product</th>
                <th className="p-3">Public Pricing</th>
                <th className="p-3">Linked Problems</th>
                <th className="p-3">Observed Complaints</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
              {(data?.items || []).map((c) => (
                <tr key={c.id}>
                  <td className="p-3 font-medium">{c.name}</td>
                  <td className="p-3 text-slate-500">{c.public_pricing}</td>
                  <td className="p-3">{c.linked_problems_count}</td>
                  <td className="p-3 text-xs text-slate-500 max-w-md">
                    {c.common_complaints[0] || "No complaints linked yet"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
