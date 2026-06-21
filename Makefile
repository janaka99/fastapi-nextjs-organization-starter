.PHONY: up down build logs shell-server shell-client db-shell migrate makemigration seed

up:
	docker compose up

up-d:
	docker compose up -d

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f

logs-server:
	docker compose logs -f server

logs-client:
	docker compose logs -f client

shell-server:
	docker compose exec server bash

shell-client:
	docker compose exec client sh

db-shell:
	docker compose exec db psql -U postgres -d app_db


re-create:
	docker compose up -d --force-recreate server

# --- Alembic (wired up in Part B) ---
migrate:
	docker compose exec server alembic upgrade head

makemigration:
	docker compose exec server alembic revision --autogenerate -m "$(name)"

seed:
	docker compose exec server python -m app.db.seed



