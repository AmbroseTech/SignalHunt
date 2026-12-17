import React from "react";
import Link from "next/link";
import type { Metadata } from "next";
import { ExternalLink, Radar } from "lucide-react";

const INTERNAL_API =
  process.env.INTERNAL_API_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

async function fetchPublicReport(slug: string) {
  try {
    const res = await fetch(`${INTERNAL_API}/reports/public/${encodeURIComponent(slug)}`, {
      cache: "no-store",
    });
    if (!res.ok) return null;
    return res.json();
  } catch {
    return null;
  }
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const report = await fetchPublicReport(slug);
  if (!report) {
    return { title: "Opportunity Report — SignalHunt" };
  }
  return {
    title: `${report.title} — SignalHunt Opportunity Report`,
    description: report.summary || "Evidence-backed market intelligence report on SignalHunt.",
    openGraph: {
      title: report.title,
      description: report.summary,
      type: "article",
    },
  };
}

export default async function PublicOpportunityReportPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const report = await fetchPublicReport(slug);

  if (!report) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center p-6">
        <div className="max-w-md text-center">
          <h1 className="text-2xl font-bold">Public report not found</h1>
          <p className="text-sm text-slate-400 mt-2">
            This report may be private or no longer published.
          </p>
          <Link href="/discover" className="inline-block mt-5 text-sky-400 hover:underline text-sm">
            Explore public discoveries &rarr;
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-900/70">
        <div className="max-w-4xl mx-auto px-4 h-16 flex items-center justify-between">
          <Link href="/" className="flex items-center gap-2 font-bold">
            <Radar className="w-5 h-5 text-sky-400" />
            <span>SignalHunt</span>
          </Link>
          <Link
            href="/register"
            className="text-xs font-semibold bg-sky-500 text-slate-950 px-3.5 py-2 rounded-lg"
          >
            Discover your next opportunity
          </Link>
        </div>
      </header>

      <article className="max-w-4xl mx-auto px-4 py-12 space-y-8">
        <div>
          <div className="flex flex-wrap items-center gap-2 text-xs text-sky-400 font-medium">
            <span>{report.problem?.industry || "Market Intelligence"}</span>
            <span>&middot;</span>
            <span>By {report.author_name}</span>
            <span>&middot;</span>
            <span>{report.view_count} views</span>
            {report.problem?.is_sample_data && (
              <span className="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300">Sample Data</span>
            )}
          </div>
          <h1 className="mt-3 text-3xl md:text-4xl font-bold">{report.title}</h1>
          <p className="mt-4 text-slate-300 leading-relaxed">{report.summary}</p>
        </div>

        <div className="grid sm:grid-cols-3 gap-4">
          <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
            <div className="text-xs text-slate-400">Opportunity Score</div>
            <div className="text-2xl font-bold text-sky-400 mt-1">
              {report.score?.total_score != null ? `${report.score.total_score}/100` : "Insufficient data"}
            </div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
            <div className="text-xs text-slate-400">Supporting Evidence</div>
            <div className="text-2xl font-bold text-emerald-400 mt-1">
              {report.evidence?.length || 0} records
            </div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
            <div className="text-xs text-slate-400">Affected Segment</div>
            <div className="text-sm font-semibold mt-2">{report.problem?.affected_segment}</div>
          </div>
        </div>

        {report.analysis && (
          <section className="rounded-xl border border-slate-800 bg-slate-900 p-6 space-y-4">
            <h2 className="text-xl font-semibold">Opportunity Analysis</h2>
            <p className="text-sm text-slate-300">{report.analysis.executive_summary}</p>
            <div>
              <h3 className="text-sm font-semibold text-sky-400">Smallest Viable Solution (Hypothesis)</h3>
              <p className="text-sm text-slate-300 mt-1">{report.analysis.smallest_viable_solution}</p>
            </div>
            <p className="text-xs text-slate-400 border-t border-slate-800 pt-3">
              {report.analysis.epistemic_notice}
            </p>
          </section>
        )}

        <section className="space-y-3">
          <h2 className="text-xl font-semibold">Linked Public Evidence</h2>
          {(report.evidence || []).map(
            (ev: { source_name: string; source_url: string; excerpt: string; observed_at: string }, i: number) => (
              <div key={i} className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                <div className="flex items-center justify-between gap-2 text-xs text-slate-400">
                  <span className="font-medium text-slate-200">{ev.source_name}</span>
                  <a
                    href={ev.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-sky-400 hover:underline"
                  >
                    Original source <ExternalLink className="w-3 h-3" />
                  </a>
                </div>
                <p className="mt-2 text-sm text-slate-300">{ev.excerpt}</p>
              </div>
            )
          )}
        </section>

        <div className="rounded-2xl border border-sky-500/30 bg-sky-500/10 p-6 text-center">
          <p className="font-semibold text-lg">{report.cta}</p>
          <Link
            href="/register"
            className="inline-block mt-4 bg-sky-500 hover:bg-sky-400 text-slate-950 font-semibold px-5 py-2.5 rounded-lg text-sm"
          >
            Start Free on SignalHunt
          </Link>
        </div>
      </article>
    </div>
  );
}
