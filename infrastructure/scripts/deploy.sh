#!/usr/bin/env bash
set -euo pipefail

# SignalHunt Production Deployment Script
# Idempotent deploy for any Linux host with Docker & Docker Compose v2.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "ERROR: required command '$1' is not installed." >&2
    exit 1
  fi
}

require_cmd docker
require_cmd openssl
require_cmd curl

if ! docker compose version >/dev/null 2>&1; then
  echo "ERROR: Docker Compose v2 ('docker compose') is required." >&2
  exit 1
fi

ENV_FILE="${ENV_FILE:-.env}"
if [ ! -f "$ENV_FILE" ]; then
  echo "No $ENV_FILE found — bootstrapping from .env.example with generated secrets..."
  cp .env.example "$ENV_FILE"
  GENERATED_SECRET="$(openssl rand -hex 32)"
  GENERATED_DB_PASS="$(openssl rand -hex 24)"
  sed -i "s|^APP_ENV=.*|APP_ENV=production|" "$ENV_FILE"
  sed -i "s|^APP_DEBUG=.*|APP_DEBUG=false|" "$ENV_FILE"
  sed -i "s|^ALLOW_SAMPLE_DATA_SEED=.*|ALLOW_SAMPLE_DATA_SEED=false|" "$ENV_FILE"
  sed -i "s|^SECRET_KEY=.*|SECRET_KEY=${GENERATED_SECRET}|" "$ENV_FILE"
  sed -i "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=${GENERATED_DB_PASS}|" "$ENV_FILE"
  sed -i "s|signalhunt_dev_password|${GENERATED_DB_PASS}|g" "$ENV_FILE"
  chmod 600 "$ENV_FILE"
  echo "Created $ENV_FILE with chmod 600."
fi

# shellcheck disable=SC1090
set -a
source "$ENV_FILE"
set +a

# Secret hygiene checks for production
if [ "${APP_ENV:-production}" = "production" ]; then
  if [ -z "${SECRET_KEY:-}" ] || [[ "$SECRET_KEY" == *"change-me"* ]] || [ "${#SECRET_KEY}" -lt 32 ]; then
    echo "ERROR: SECRET_KEY must be at least 32 random characters in production." >&2
    exit 1
  fi
  if [ -z "${POSTGRES_PASSWORD:-}" ] || [[ "$POSTGRES_PASSWORD" == *"dev_password"* ]]; then
    echo "ERROR: POSTGRES_PASSWORD must not use the development default in production." >&2
    exit 1
  fi
fi

COMPOSE_FILES=(-f docker-compose.yml -f docker-compose.prod.yml)
PROFILE_ARGS=()
if [ "${AI_PROVIDER:-deterministic}" = "ollama" ]; then
  PROFILE_ARGS=(--profile ai)
fi

echo "Validating Docker Compose configuration..."
docker compose "${COMPOSE_FILES[@]}" "${PROFILE_ARGS[@]}" config -q

echo "Building and starting SignalHunt services..."
docker compose "${COMPOSE_FILES[@]}" "${PROFILE_ARGS[@]}" up -d --build --remove-orphans

echo "Waiting for health and readiness probes..."
HEALTH_URL="http://127.0.0.1:${HTTP_PORT:-80}/health"
READY_URL="http://127.0.0.1:${HTTP_PORT:-80}/ready"

for i in $(seq 1 30); do
  if curl -fsS "$HEALTH_URL" >/dev/null 2>&1 && curl -fsS "$READY_URL" >/dev/null 2>&1; then
    echo "SignalHunt is healthy and ready!"
    break
  fi
  if [ "$i" -eq 30 ]; then
    echo "ERROR: SignalHunt failed health/readiness checks after 60s." >&2
    docker compose "${COMPOSE_FILES[@]}" logs --tail=80 backend frontend nginx
    exit 1
  fi
  sleep 2
done

if [ -n "${ADMIN_EMAIL:-}" ] && [ -n "${ADMIN_PASSWORD:-}" ]; then
  echo "Ensuring admin user ($ADMIN_EMAIL) exists..."
  docker compose "${COMPOSE_FILES[@]}" exec -T \
    -e ADMIN_EMAIL="$ADMIN_EMAIL" \
    -e ADMIN_PASSWORD="$ADMIN_PASSWORD" \
    backend python -m app.services.cli create-admin
fi

echo "Deployment complete. Public URL: ${APP_PUBLIC_URL:-http://localhost}"
