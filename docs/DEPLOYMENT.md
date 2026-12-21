# Deployment Guide

SignalHunt ships with both a **one-command host deploy script** (`infrastructure/scripts/deploy.sh`) and an **automated GitHub Actions CD workflow** (`.github/workflows/deploy.yml`) that handles environment variables and secrets safely.

## Option 1: Direct Deploy on Your Linux Host / VPS

Requirements: Ubuntu/Debian/Rocky Linux with Docker Engine and Docker Compose v2.

```bash
git clone https://github.com/AmbroseTech/SignalHunt.git /opt/signalhunt
cd /opt/signalhunt
chmod +x infrastructure/scripts/deploy.sh

# First run bootstraps .env (chmod 600) with cryptographically generated
# SECRET_KEY and POSTGRES_PASSWORD, builds containers, runs migrations,
# and verifies /health and /ready.
./infrastructure/scripts/deploy.sh
```

Set your domain, payment gateway credentials, and optional SMTP credentials in `/opt/signalhunt/.env` (`chmod 600`), then re-run `./infrastructure/scripts/deploy.sh`.

### Automatic HTTPS / TLS (Caddy)
Point your domain's DNS `A` record at your server IP and run Caddy with the bundled config:
```bash
DOMAIN=signalhunt.yourdomain.com caddy run --config infrastructure/caddy/Caddyfile
```

### Create the First Admin Account
```bash
ADMIN_EMAIL=admin@yourdomain.com ADMIN_PASSWORD='StrongPassword123!' ./infrastructure/scripts/deploy.sh
```

## Option 2: Automated GitHub Actions CD (`.github/workflows/deploy.yml`)

Configure these **GitHub Repository / Environment (`production`) Secrets**:

| Secret | Required | Purpose |
| --- | --- | --- |
| `DEPLOY_HOST` | Yes | Target server IP or hostname |
| `DEPLOY_USER` | Yes | SSH user with Docker access (e.g., `ubuntu`) |
| `DEPLOY_SSH_KEY` | Yes | Private SSH key for the host |
| `DEPLOY_PATH` | No | Remote directory (default: `/opt/signalhunt`) |
| `APP_PUBLIC_URL` | Yes | Public HTTPS URL (e.g., `https://signalhunt.yourdomain.com`) |
| `CORS_ORIGINS` | Yes | Allowed origins (e.g., `https://signalhunt.yourdomain.com`) |
| `SECRET_KEY` | Yes | 32+ byte random JWT signing key (`openssl rand -hex 32`) |
| `POSTGRES_PASSWORD` | Yes | Strong PostgreSQL password (`openssl rand -hex 24`) |
| `BILLING_MODE` | No | `production` (default in CD) or `development` |
| `PAYMENT_PROVIDER` | No | `pesapal` (backend-only; never surfaced in UI) |
| `PESAPAL_ENV` | No | `live` or `sandbox` |
| `PESAPAL_CONSUMER_KEY` | For paid plans | Server-side payment gateway consumer key |
| `PESAPAL_CONSUMER_SECRET` | For paid plans | Server-side payment gateway consumer secret |
| `PESAPAL_IPN_ID` | Optional | Pre-registered IPN ID (auto-registered if omitted) |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USERNAME` / `SMTP_PASSWORD` / `SMTP_FROM_EMAIL` | Optional | Email notifications |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | Optional | Enables "Continue with Google" OAuth 2.0 sign-in (`/auth/google/callback`) |
| `COLLECTOR_GITHUB_TOKEN` | Optional | Higher GitHub API rate limits for public issue discovery |

Then trigger **Actions → Deploy SignalHunt → Run workflow**.

## Backups & Operations
- Database backup: `make backup` (writes timestamped SQL dump to `backups/`)
- Database restore: `make restore FILE=backups/signalhunt-YYYYMMDD_HHMMSS.sql`
- Verify health: `curl -fsS http://127.0.0.1/health && curl -fsS http://127.0.0.1/ready`
