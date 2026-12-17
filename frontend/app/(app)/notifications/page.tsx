"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";

export default function NotificationsPage() {
  const { user } = useAuth();
  const { data, refetch } = useQuery({
    queryKey: ["notifications"],
    enabled: !!user,
    queryFn: () =>
      apiFetch<{
        unread_count: number;
        items: { id: string; title: string; body: string; is_read: boolean; created_at: string }[];
      }>("/notifications"),
  });

  if (!user) {
    return (
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 p-8 text-center text-sm text-slate-500">
        Sign in to view notifications. <Link href="/login" className="text-sky-500 hover:underline">Sign in</Link>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Notifications</h1>
      {(data?.items || []).length === 0 ? (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 p-8 text-center text-sm text-slate-500">
          You are all caught up.
        </div>
      ) : (
        (data?.items || []).map((n) => (
          <div
            key={n.id}
            className={`rounded-xl border p-4 flex items-center justify-between gap-4 ${
              n.is_read
                ? "border-slate-200 dark:border-slate-800 opacity-75"
                : "border-sky-500/40 bg-sky-500/5"
            }`}
          >
            <div>
              <h2 className="font-semibold text-sm">{n.title}</h2>
              <p className="text-xs text-slate-500 mt-1">{n.body}</p>
            </div>
            {!n.is_read && (
              <button
                onClick={async () => {
                  await apiFetch(`/notifications/${n.id}/read`, { method: "POST" });
                  refetch();
                }}
                className="text-xs text-sky-500 hover:underline shrink-0"
              >
                Mark read
              </button>
            )}
          </div>
        ))
      )}
    </div>
  );
}
