# SignalHunt Development Progress

## Completed Phases
- **Phase 1 — Repository & Architecture**: Monorepo layout (`backend/`, `frontend/`, `infrastructure/`, `docs/`, `.github/workflows/`), environment configuration (`.env.example`), and `Makefile`.
- **Phase 2 — Docker Infrastructure**: Multi-stage non-root Dockerfiles for backend and frontend, `docker-compose.yml`, `docker-compose.dev.yml`, `docker-compose.prod.yml`, optional `ai` profile for Ollama, dedicated one-shot `migrator` service, Nginx reverse proxy, and PostgreSQL backup/restore scripts.
- **Phase 3 — Backend Foundations**: FastAPI app with `/health` and `/ready`, 35 SQLAlchemy 2 models with UUID PKs and Alembic initial migration (`0001_initial_schema.py`), Argon2id auth + JWT refresh token rotation, RBAC, SSRF protection, rate limiting, and untrusted-content sanitizer.
- **Phase 4 — Source Collection Engine**: Modular `BaseSourceAdapter` with `GitHubAdapter`, `RSSAdapter`, `PublicWebsiteAdapter` (`robots.txt` + SSRF-safe), `UserURLAdapter`, fault-isolated `execute_source_run`, and Celery worker/scheduler queues.
- **Phase 5 — Intelligence Engine & REST API**: Normalization, deterministic extraction across 16 industries & 6 categories, TF-IDF cosine semantic clustering, transparent 7-dimension weighted scoring with `insufficient_data` guard, trend velocity engine with `insufficient_history` guard, `OllamaAIProvider` with automatic deterministic fallback, Markdown/PDF export, SVG shareable cards, and 74 `/api/v1/` routes.
- **Phase 6 & 7 — Frontend, Growth & Monetization**: Next.js 15 App Router UI with dark/light mode covering Landing, Auth, Dashboard, Discover, Problem/Opportunity Detail, Trend Radar, Competitors, Customer Voice, Watchlists, Validation Lab, Public SEO Opportunity Reports (`/opportunities/[slug]`), Embeddable Widgets, Sources, Notifications, Billing (local dev mode), Settings/Referrals, Admin, and Docs.
- **Phase 8 — Testing & Hardening**: 24 backend pytest tests (auth, RBAC, SSRF security, sanitization, extraction, clustering, scoring, trends, Ollama fallback, mocked GitHub/RSS adapters, fault isolation, full E2E API flow) and 4 frontend Vitest tests + `tsc --noEmit` + `next build`.
- **Phase 9 — CI/CD & Documentation**: GitHub Actions workflow (`.github/workflows/ci.yml`) testing backend lint, fresh PostgreSQL migrations, pytest, frontend typecheck/vitest/build, and Docker Compose validation/builds; complete `docs/` suite.

## Known Limitations
- Production payment gateway (e.g., Stripe/Paddle webhook implementation) is intentionally abstracted behind `BillingProvider`; `BILLING_MODE=production` returns an honest `503` unavailable state until a concrete provider adapter is wired.
- Email delivery (`EmailProvider`) defaults to `NoopEmailProvider` while in-app notifications are active.
- Semantic clustering uses scikit-learn TF-IDF cosine similarity by default so it runs quickly without a GPU; dense embeddings (`sentence-transformers` / `pgvector`) can be plugged into `app/intelligence/clustering.py` later.
