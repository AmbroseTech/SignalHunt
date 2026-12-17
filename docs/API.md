# API Reference

All REST endpoints are versioned under `/api/v1/`. Interactive OpenAPI documentation is available at `/docs`.

## Health Probes
- `GET /health` — Process liveness probe.
- `GET /ready` — Dependency readiness probe (PostgreSQL & Redis).

## Key Endpoint Groups
- **Auth**: `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me`, `PUT /auth/profile`, `GET /auth/export-data`, `DELETE /auth/delete-account`
- **Discovery**: `GET /discover`, `GET /problems`, `GET /problems/{id}`, `GET /problems/{id}/evidence`, `POST /problems/{id}/merge`, `GET /industries`, `GET /categories`
- **Opportunities**: `GET /opportunities`, `GET /opportunities/{id}`, `POST /opportunities/{id}/analyze`, `GET /opportunities/{id}/report?format=json|markdown|pdf`, `GET /opportunities/{id}/card.svg`
- **Trends**: `GET /trends?window=24h|7d|30d|90d|all`, `GET /trends/emerging`, `GET /trends/{id}/history`
- **Competitors**: `GET /competitors`, `POST /competitors`
- **Watchlists**: `GET/POST /watchlists`, `PUT/DELETE /watchlists/{id}`, `POST/DELETE /watchlists/{id}/items`, `GET/POST/DELETE /saved-opportunities`
- **Validation Lab**: `GET/POST /validation/projects`, `GET/PUT /validation/projects/{id}`, `POST /validation/projects/{id}/interviews`, `POST /validation/projects/{id}/responses`
- **Public Reports**: `GET/POST /reports`, `PUT/DELETE /reports/{id}`, `GET /reports/public`, `GET /reports/public/weekly-digest`, `GET /reports/public/{slug}`, `GET /reports/public/{slug}/widget`
- **Sources**: `GET /sources`, `GET /sources/health`, `POST /sources` (admin), `POST /sources/{id}/run` (admin), `POST /sources/submit-url`
- **Analytics**: `GET /analytics/dashboard`, `GET /analytics/customer-voice`
- **Billing, Notifications, Referrals, Admin**: `/billing/*`, `/notifications/*`, `/referrals/code`, `/admin/*`
