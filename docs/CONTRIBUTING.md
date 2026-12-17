# Contributing

1. Run backend lint and tests: `cd backend && ruff check app tests && pytest -v`
2. Run frontend typecheck, tests, and build: `cd frontend && npm run typecheck && npm test && npm run build`
3. Validate Docker Compose configs: `docker compose config -q`
4. Adding a new data source: subclass `BaseSourceAdapter` in `backend/app/collectors/`, register it in `app/collectors/registry.py`, enforce `validate_public_url` and `robots.txt` compliance, and add mocked unit tests in `backend/tests/`.
