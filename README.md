# SignalHunt

**Discover problems. Find opportunities. Build what people need.**

SignalHunt is an evidence-backed global market intelligence and opportunity discovery platform. It collects permitted public discussions (GitHub issues, RSS/Atom feeds, public websites, and user-submitted URLs), extracts structured problem records, clusters semantically similar complaints, calculates transparent 7-dimension opportunity scores, tracks discussion trends, and helps founders validate real demand—all **without requiring paid AI APIs or mandatory local GPUs**.

## Quick Start (Docker Compose)

```bash
cp .env.example .env
docker compose up --build
```

Once healthy, SignalHunt is served through Nginx at `http://localhost` (API docs at `http://localhost/docs`, health at `http://localhost/health` and `http://localhost/ready`).

### Optional Local AI Profile (Ollama)

SignalHunt works out of the box with `AI_PROVIDER=deterministic`. To enable local LLM analysis with Ollama:

```bash
AI_PROVIDER=ollama docker compose --profile ai up --build
```

### Common Commands (`Makefile`)

| Command | Description |
| --- | --- |
| `make up` | Start all services (`postgres`, `redis`, `migrator`, `backend`, `worker`, `scheduler`, `frontend`, `nginx`) |
| `make up-ai` | Start all services including optional `ollama` profile |
| `make down` | Stop services |
| `make logs` | Tail container logs |
| `make migrate` | Run Alembic database migrations |
| `make create-admin` | Create or promote an administrator user |
| `make seed-sample` | Load explicitly labelled local demonstration records (`is_sample_data=true`) |
| `make test` | Run backend (`pytest`) and frontend (`vitest`) test suites |
| `make backup` | Dump PostgreSQL database to `backups/` |
| `make restore FILE=...` | Restore PostgreSQL from a SQL backup |

## Architecture Highlights

- **Frontend**: Next.js 15 (App Router), TypeScript, React 19, Tailwind CSS, Recharts, TanStack Query, Zod, Dark/Light mode.
- **Backend**: Python 3.12, FastAPI, SQLAlchemy 2, Alembic (35 normalized tables), PostgreSQL 16, Redis 7, Celery workers + Beat scheduler.
- **Intelligence**: Content normalization, PII/prompt-injection sanitization, deterministic problem extraction, scikit-learn TF-IDF cosine clustering, transparent 7-dimension weighted scoring with honest `insufficient_data` handling, and pluggable `AIProvider` (`DeterministicAIProvider` + optional `OllamaAIProvider`).
- **Security**: Argon2id password hashing, JWT access tokens + rotating refresh tokens, RBAC, SSRF protection (blocks localhost, private IPs, cloud metadata, and internal Docker service hostnames), `robots.txt` compliance, rate limiting, and audit logging.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [API Reference](docs/API.md)
- [Database Schema](docs/DATABASE.md)
- [Docker & Local Development](docs/DOCKER.md)
- [Security & Privacy](docs/SECURITY.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Contributing](docs/CONTRIBUTING.md)
- [Development Progress](DEVELOPMENT_PROGRESS.md)
