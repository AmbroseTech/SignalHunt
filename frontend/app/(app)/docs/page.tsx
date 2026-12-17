import React from "react";

export default function DocsPage() {
  return (
    <div className="space-y-6 max-w-3xl">
      <h1 className="text-2xl font-bold">SignalHunt Documentation</h1>
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4 text-sm text-slate-600 dark:text-slate-300">
        <section>
          <h2 className="font-semibold text-base text-slate-900 dark:text-slate-100">Evidence-First Philosophy</h2>
          <p className="mt-1">
            Every problem record in SignalHunt links back to its original public source URL. When fewer than two
            supporting records exist, SignalHunt displays an <strong>Insufficient Data</strong> status rather than
            fabricating an opportunity score.
          </p>
        </section>
        <section>
          <h2 className="font-semibold text-base text-slate-900 dark:text-slate-100">Free-First AI Architecture</h2>
          <p className="mt-1">
            By default, SignalHunt runs with <code>AI_PROVIDER=deterministic</code>, using deterministic extraction,
            TF-IDF semantic clustering, and transparent 7-dimension weighted scoring. To enable local LLM analysis,
            start Docker Compose with <code>docker compose --profile ai up --build</code> and set{" "}
            <code>AI_PROVIDER=ollama</code>.
          </p>
        </section>
        <section>
          <h2 className="font-semibold text-base text-slate-900 dark:text-slate-100">REST API</h2>
          <p className="mt-1">
            Interactive OpenAPI documentation is available at <code>/docs</code> on the backend service, with versioned
            endpoints under <code>/api/v1/</code>.
          </p>
        </section>
      </div>
    </div>
  );
}
