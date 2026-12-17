#!/usr/bin/env bash
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-backups}"
mkdir -p "$BACKUP_DIR"

TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
OUT_FILE="${BACKUP_DIR}/signalhunt-${TIMESTAMP}.sql"

POSTGRES_USER="${POSTGRES_USER:-signalhunt}"
POSTGRES_DB="${POSTGRES_DB:-signalhunt}"

docker compose exec -T postgres pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists > "$OUT_FILE"
echo "Backup written to ${OUT_FILE}"
