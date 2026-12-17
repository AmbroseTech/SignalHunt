.PHONY: up up-ai down logs rebuild migrate create-admin seed-sample test test-backend test-frontend reset-dev backup restore

up:
	docker compose up --build -d

up-ai:
	docker compose --profile ai up --build -d

down:
	docker compose down

logs:
	docker compose logs -f --tail=100

rebuild:
	docker compose build --no-cache && docker compose up -d

migrate:
	docker compose run --rm backend alembic upgrade head

create-admin:
	docker compose run --rm backend python -m app.services.cli create-admin

seed-sample:
	docker compose run --rm backend python -m app.services.cli seed-sample

test: test-backend test-frontend

test-backend:
	cd backend && pytest -v

test-frontend:
	cd frontend && npm test -- --run

reset-dev:
	docker compose down -v
	docker compose up --build -d

backup:
	./infrastructure/scripts/backup-db.sh

restore:
	@if [ -z "$(FILE)" ]; then echo "Usage: make restore FILE=backups/signalhunt-YYYYMMDD.sql"; exit 1; fi
	./infrastructure/scripts/restore-db.sh "$(FILE)"
