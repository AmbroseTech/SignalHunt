# Deployment Guide

## Pre-Deployment Checklist
1. Copy `.env.example` to `.env` and set a cryptographically strong `SECRET_KEY` (at least 32 random bytes) and strong `POSTGRES_PASSWORD`.
2. Set `APP_ENV=production`, `APP_DEBUG=false`, `ALLOW_SAMPLE_DATA_SEED=false`, and `APP_PUBLIC_URL=https://your-domain.example`.
3. Terminate TLS/HTTPS at a reverse proxy (Caddy, Nginx with Certbot, or cloud load balancer) in front of the `nginx` service.
4. Keep PostgreSQL, Redis, and Ollama bound strictly to the internal Docker network (`docker-compose.prod.yml`).
5. Run `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build`.
6. Create an administrator account: `ADMIN_EMAIL=... ADMIN_PASSWORD=... make create-admin`.
7. Verify `/health` and `/ready` return `200 OK`.
8. Schedule regular backups using `infrastructure/scripts/backup-db.sh`.
