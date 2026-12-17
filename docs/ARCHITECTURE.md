# Architecture

SignalHunt is structured as a modular monolith with independent Celery background workers behind an Nginx reverse proxy.

## Services
1. **nginx**: Routes `/api/*`, `/health`, `/ready`, `/docs` to `backend:8000` and `/*` to `frontend:3000`.
2. **frontend**: Next.js 15 App Router (standalone production build) consuming `/api/v1`.
3. **backend**: FastAPI application serving REST endpoints, authentication, and synchronous exports.
4. **migrator**: One-shot container running `alembic upgrade head` and base reference seeding before backend/worker startup (prevents concurrent migration races).
5. **worker**: Celery worker listening on `collection`, `extraction`, `intelligence`, `reports`, `notifications`, and `cleanup` queues.
6. **scheduler**: Celery Beat triggering periodic collection and expired-token cleanup.
7. **postgres**: PostgreSQL 16 with named persistent volume (`signalhunt_pgdata`).
8. **redis**: Redis 7 (AOF enabled) for Celery broker/results and rate-limiting.
9. **ollama** (optional `ai` profile): Local LLM inference with persistent model volume (`signalhunt_ollama`).

## Epistemic Integrity
- Observed evidence (`ProblemEvidence`) always links to `RawDocument.canonical_url`.
- Opportunity scores require at least 2 supporting observations; single-observation problems report `status="insufficient_data"`.
- Validation Lab strictly separates generated hypotheses from recorded customer interviews, survey responses, and signups.
