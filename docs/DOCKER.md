# Docker & Local Development

## Minimum Hardware Requirements
- **Without Ollama (deterministic mode)**: 2 vCPU, 2 GB RAM, 5 GB disk (no GPU required).
- **With Ollama (`--profile ai`)**: 4+ vCPU, 8+ GB RAM (16 GB recommended for 3B–8B models), 15+ GB disk.

## Workflows
- Standard stack: `docker compose up --build`
- Development with exposed DB/Redis/API/UI ports: `docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build`
- Production stack (DB/Redis/Ollama internal only): `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build`
- Optional local AI: `AI_PROVIDER=ollama docker compose --profile ai up --build`
- Backup & Restore: `make backup` and `make restore FILE=backups/signalhunt-YYYYMMDD_HHMMSS.sql`
