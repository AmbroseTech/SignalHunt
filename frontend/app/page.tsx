import React from "react";
import Link from "next/link";
import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Compass,
  Database,
  FileText,
  FlaskConical,
  Radar,
  ShieldCheck,
} from "lucide-react";

const FEATURES = [
  {
    icon: Database,
    title: "Compliant Public Collection",
    desc: "Collects permitted public discussions from GitHub issues, RSS/Atom feeds, and user-submitted URLs with robots.txt and SSRF enforcement.",
  },
  {
    icon: Compass,
    title: "Evidence-First Discovery",
    desc: "Every problem record links directly back to verifiable public sources. Never fabricated demand or synthetic quotes.",
  },
  {
    icon: ShieldCheck,
    title: "Transparent Weighted Scoring",
    desc: "7 configurable dimensions explain every point of an opportunity score—and honestly flag insufficient data instead of guessing.",
  },
  {
    icon: Activity,
    title: "Trend Radar",
    desc: "Tracks discussion velocity across 24h, 7d, 30d, and 90d windows based strictly on stored observations.",
  },
  {
    icon: FlaskConical,
    title: "Opportunity Validation Lab",
    desc: "Generates interview scripts and separates AI/deterministic hypotheses from real-world interviews, signups, and waitlist outcomes.",
  },
  {
    icon: FileText,
    title: "Shareable Public Reports",
    desc: "Publish SEO-ready opportunity reports with Open Graph cards, Markdown/PDF exports, and embeddable widgets.",
  },
];

const PLANS = [
  { name: "Free", price: "$0", desc: "Explore discoveries, basic search, 1 watchlist, and 2 validation workspaces." },
  { name: "Pro", price: "$19/mo", desc: "Advanced filters, unlimited watchlists, full reports, PDF/MD export, and trend radar." },
  { name: "Agency", price: "$79/mo", desc: "Client research workspaces, branded reports, API access, and 5 team seats." },
  { name: "Business", price: "$149/mo", desc: "High-volume monitoring, advanced analytics, API access, and 20 team seats." },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800/80 sticky top-0 z-20 bg-slate-950/90 backdrop-blur">
        <div className="max-w-6xl mx-auto px-4 h-16 flex items-center justify-between">
          <Link href="/" className="flex items-center gap-2 font-bold text-lg">
            <Radar className="w-6 h-6 text-sky-400" />
            <span>SignalHunt</span>
          </Link>
          <nav className="hidden md:flex items-center gap-6 text-sm text-slate-300">
            <a href="#how-it-works" className="hover:text-white">How it works</a>
            <a href="#features" className="hover:text-white">Features</a>
            <a href="#pricing" className="hover:text-white">Pricing</a>
            <a href="#faq" className="hover:text-white">FAQ</a>
            <Link href="/discover" className="hover:text-white">Live Discovery</Link>
          </nav>
          <div className="flex items-center gap-3">
            <Link href="/login" className="text-sm text-slate-300 hover:text-white px-3 py-1.5">
              Sign in
            </Link>
            <Link
              href="/register"
              className="text-sm font-medium bg-sky-500 hover:bg-sky-400 text-slate-950 px-4 py-2 rounded-lg transition"
            >
              Get started
            </Link>
          </div>
        </div>
      </header>

      <main>
        {/* Hero */}
        <section className="max-w-5xl mx-auto px-4 pt-20 pb-16 text-center">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-sky-500/30 bg-sky-500/10 text-sky-300 text-xs font-medium mb-6">
            Free-first open-source intelligence &middot; Works without paid AI APIs
          </div>
          <h1 className="text-4xl md:text-6xl font-bold tracking-tight leading-tight">
            Stop guessing what to build.{" "}
            <span className="text-sky-400">Discover what people actually need.</span>
          </h1>
          <p className="mt-6 text-lg md:text-xl text-slate-300 max-w-2xl mx-auto">
            SignalHunt turns real-world frustrations into evidence-backed business opportunities.
          </p>
          <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
            <Link
              href="/discover"
              className="inline-flex items-center gap-2 bg-sky-500 hover:bg-sky-400 text-slate-950 font-semibold px-6 py-3 rounded-lg transition"
            >
              Explore Discovery Engine <ArrowRight className="w-4 h-4" />
            </Link>
            <Link
              href="/dashboard"
              className="inline-flex items-center gap-2 border border-slate-700 hover:border-slate-500 px-6 py-3 rounded-lg font-medium text-slate-200 transition"
            >
              Open Dashboard
            </Link>
          </div>
        </section>

        {/* How it works */}
        <section id="how-it-works" className="max-w-6xl mx-auto px-4 py-16 border-t border-slate-800/80">
          <h2 className="text-2xl md:text-3xl font-bold text-center">How SignalHunt Works</h2>
          <div className="mt-10 grid md:grid-cols-4 gap-6">
            {[
              ["1. Collect", "Ingest permitted public GitHub issues, RSS feeds, and user-submitted URLs."],
              ["2. Extract & Cluster", "Normalize content, detect problem statements, and group semantically similar complaints."],
              ["3. Score Transparently", "Compute a 7-dimension weighted score with linked evidence and honest data-sufficiency checks."],
              ["4. Validate & Share", "Track real customer interviews in the Validation Lab and publish SEO opportunity reports."],
            ].map(([title, desc]) => (
              <div key={title} className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
                <h3 className="font-semibold text-sky-400">{title}</h3>
                <p className="mt-2 text-sm text-slate-300">{desc}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Features */}
        <section id="features" className="max-w-6xl mx-auto px-4 py-16 border-t border-slate-800/80">
          <h2 className="text-2xl md:text-3xl font-bold text-center">Built for Evidence, Not Hype</h2>
          <div className="mt-10 grid md:grid-cols-3 gap-6">
            {FEATURES.map((f) => {
              const Icon = f.icon;
              return (
                <div key={f.title} className="rounded-xl border border-slate-800 bg-slate-900/50 p-6">
                  <Icon className="w-6 h-6 text-sky-400" />
                  <h3 className="mt-4 font-semibold text-lg">{f.title}</h3>
                  <p className="mt-2 text-sm text-slate-400">{f.desc}</p>
                </div>
              );
            })}
          </div>
        </section>

        {/* Pricing */}
        <section id="pricing" className="max-w-6xl mx-auto px-4 py-16 border-t border-slate-800/80">
          <h2 className="text-2xl md:text-3xl font-bold text-center">Transparent, Configurable Pricing</h2>
          <p className="text-center text-sm text-slate-400 mt-2">
            Self-host free with Docker &amp; deterministic intelligence, or configure SaaS plans for your team.
          </p>
          <div className="mt-10 grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {PLANS.map((p) => (
              <div key={p.name} className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 flex flex-col">
                <h3 className="font-semibold text-lg">{p.name}</h3>
                <div className="mt-2 text-3xl font-bold text-sky-400">{p.price}</div>
                <p className="mt-3 text-sm text-slate-400 flex-1">{p.desc}</p>
                <Link
                  href="/register"
                  className="mt-6 block text-center py-2 px-4 rounded-lg border border-slate-700 hover:border-sky-400 text-sm font-medium transition"
                >
                  Choose {p.name}
                </Link>
              </div>
            ))}
          </div>
        </section>

        {/* FAQ */}
        <section id="faq" className="max-w-4xl mx-auto px-4 py-16 border-t border-slate-800/80">
          <h2 className="text-2xl md:text-3xl font-bold text-center">Frequently Asked Questions</h2>
          <div className="mt-8 space-y-4">
            {[
              [
                "Does SignalHunt require OpenAI or paid AI API keys?",
                "No. SignalHunt works out of the box with deterministic extraction, TF-IDF semantic clustering, and transparent scoring. Local Ollama inference is an optional Docker Compose profile.",
              ],
              [
                "Where does the problem evidence come from?",
                "Every record comes from configured permitted public sources (GitHub REST API, RSS/Atom feeds, or user-submitted public URLs) and preserves links back to original discussions.",
              ],
              [
                "Does an opportunity score guarantee profitability?",
                "No. Scores transparently summarize observed discussion frequency, severity, dissatisfaction, and willingness-to-pay signals. Use the Validation Lab to confirm real customer demand.",
              ],
            ].map(([q, a]) => (
              <div key={q} className="rounded-xl border border-slate-800 bg-slate-900/50 p-5">
                <h3 className="font-semibold flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-sky-400 shrink-0" /> {q}
                </h3>
                <p className="mt-2 text-sm text-slate-400">{a}</p>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-800 py-8 text-center text-xs text-slate-500">
        SignalHunt &mdash; Discover problems. Find opportunities. Build what people need.
      </footer>
    </div>
  );
}
