# Support Agent Platform

Monorepo for the agent orchestration platform: FastAPI + LangGraph backend,
Next.js frontend, Postgres + Redis, all containerized.

## Structure

```
apps/server/   FastAPI backend (auth, agent orchestration, API)
apps/client/   Next.js frontend (builder UI, dashboards, auth pages)
infra/nginx/   Reverse proxy config (routes /api/* to FastAPI, rest to Next.js)
```

## First-time setup

```bash
cp apps/server/.env.example apps/server/.env
cp apps/client/.env.example apps/client/.env
```

Then generate a real JWT secret and put it in `apps/server/.env`:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
```

## Running locally

```bash
make up          # builds and starts everything, logs streamed to terminal
```

Then visit:

- http://localhost — full app via nginx (mirrors prod routing)
- http://localhost:3000 — Next.js directly (bypasses nginx, for fast iteration)
- http://localhost:8000/docs — FastAPI Swagger UI directly
- http://localhost:8000/health/ready — confirms API can reach Postgres

## Common commands

See `Makefile` — `make logs-server`, `make shell-server`, `make db-shell`, etc.

## Database migrations

```bash
make migrate      # applies all migrations (creates the auth tables)
make seed          # creates a test org + admin user you can log in with
```

Seeded login (after `make seed`):

- email: `admin@example.com`
- password: `DevPassword123!`

To create a NEW migration after changing a model in `app/models/`:

```bash
make makemigration name="describe your change"
```

## Status

- [x] Part A — Project skeleton & Docker
- [x] Part B — Database schema & migrations
- [x] Part C — Auth system (FastAPI)
- [x] Part D — Auth integration (Next.js)
- [ ] Part E — Production hardening
