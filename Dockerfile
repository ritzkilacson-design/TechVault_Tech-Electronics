# TechVault — Production Dockerfile (Reflex Backend + Static Frontend Export)
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    APP_ENV=production \
    LOG_LEVEL=INFO

WORKDIR /app

# Install system dependencies required by Reflex frontend build & healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    unzip \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY rxconfig.py .
COPY techvault/ ./techvault/

# Persistent directory for SQLite database
RUN mkdir -p /app/data

# Build production static frontend bundle into /srv/frontend for Caddy/Nginx
ARG API_URL=http://localhost:8080
ENV API_URL=${API_URL}
RUN reflex init && reflex export --frontend-only --no-zip \
    && mkdir -p /srv/frontend \
    && cp -r .web/build/client/* /srv/frontend/ \
    && rm -f /app/data/techvault.db

VOLUME ["/app/data"]

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -fsS http://localhost:8000/api/health || exit 1

CMD ["reflex", "run", "--env", "prod", "--backend-only", "--backend-host", "0.0.0.0", "--backend-port", "8000"]

