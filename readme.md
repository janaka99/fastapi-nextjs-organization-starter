# FastAPI + Next.js Organization Starter

A modern, production-ready full-stack boilerplate for launching SaaS products and applications. Features a Next.js frontend, an async FastAPI backend, and Nginx reverse proxy, all containerized with Docker.

This starter kit includes a fully implemented authentication system, async database sessions (PostgreSQL), structured logging, and foundational user/organization models.

## 🚀 Tech Stack

- **Frontend:** Next.js (React), TailwindCSS, TypeScript
- **Backend:** FastAPI (Python), async SQLAlchemy, `structlog`
- **Database:** PostgreSQL, Redis
- **Infrastructure:** Docker Compose, Nginx (Reverse Proxy)
- **Features:** JWT Authentication, Global Error Handling, Request Tracing

## 📁 Structure

```text
apps/server/   FastAPI backend (auth, user/org management, API)
apps/client/   Next.js frontend (dashboards, auth pages, UI components)
infra/nginx/   Reverse proxy config (routes /api/* to FastAPI, rest to Next.js)
```

## 🛠️ First-time setup

Create the required environment files:

```bash
cp apps/server/.env.example apps/server/.env
cp apps/client/.env.example apps/client/.env
```

Generate a secure JWT secret for the backend and add it to `apps/server/.env` under `SECRET_KEY` (or the respective auth key variable):

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
```

## 💻 Running locally

Use the provided Makefile to orchestrate Docker containers:

```bash
make up          # builds and starts everything, logs streamed to terminal
```

Then visit:

- `http://localhost` — full app via nginx (mirrors production routing)
- `http://localhost:3000` — Next.js directly (bypasses nginx, useful for hot-reloading UI work)
- `http://localhost:8000/docs` — FastAPI Swagger API documentation
- `http://localhost:8000/health/ready` — confirms API can reach Postgres

## 🗄️ Database migrations

To set up the initial tables (users, organizations, auth) and seed the database with a test admin:

```bash
make migrate       # applies all alembic migrations
make seed          # creates a test org + admin user
```

**Seeded login (after `make seed`):**
- email: `admin@example.com`
- password: `DevPassword123!`

To create a NEW migration after changing a model in `apps/server/app/models/`:

```bash
make makemigration name="describe your change"
```

## 🔧 Common Commands

See `Makefile` for helpful commands:
- `make logs-server` — view only backend logs
- `make shell-server` — open a bash shell in the backend container
- `make db-shell` — open psql directly in the database container
