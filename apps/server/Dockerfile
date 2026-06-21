FROM python:3.13-slim AS base

# Prevents Python from writing .pyc files / buffers stdout (better docker logs)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install deps first (separate layer = cached unless pyproject.toml changes)
COPY pyproject.toml .
RUN pip install --upgrade pip && pip install -e ".[dev]"

# App code (mounted as a volume in dev via docker-compose.override.yml,
# copied in for real in prod builds)
COPY . .

EXPOSE 8000

# Dev default: hot reload. Prod compose file overrides this command
# to drop --reload and add multiple uvicorn workers.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]