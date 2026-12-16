# TechVault — Production Deployment & Observability Guide

TechVault supports three production deployment workflows: **Railway** (single-container Docker with automatic HTTPS), **Reflex Cloud** (managed Reflex hosting), and **Docker Compose** (self-hosted multi-container stack with Redis + Caddy).

---

## Option 1: Deploy on Railway (Recommended — Automatic HTTPS via Docker)

This repository includes [railway.json](railway.json), [Dockerfile.railway](Dockerfile.railway), [Caddyfile.railway](Caddyfile.railway), and [start-railway.sh](start-railway.sh), which bundle the Reflex backend, pre-compiled static frontend, and Caddy reverse proxy into a single Railway service.

### Step-by-Step

1. **Push your project to GitHub**
   ```bash
   git init
   git add .
   git commit -m "Deploy TechVault to Railway"
   git branch -M main
   git remote add origin https://github.com/<your-username>/<your-repo>.git
   git push -u origin main
   ```
   *(Make sure `.web/`, `.venv/`, `uploaded_files/`, and `*.db` stay ignored via `.gitignore`.)*

2. **Create a Railway Project**
   - Go to [railway.com](https://railway.com) → **New Project** → **Deploy from GitHub repo** → select your repository.
   - Railway automatically detects [railway.json](railway.json), builds [Dockerfile.railway](Dockerfile.railway), and monitors `/api/health`.

3. **Generate a Public Domain**
   - Open your service → **Settings** → **Networking** → **Generate Domain**.
   - You will receive an HTTPS URL like `https://<your-app>.up.railway.app`.
   - Reflex automatically rewrites `localhost` to your Railway HTTPS/WSS domain — no manual `API_URL` build variable is required!

4. **Persist Your Database & Uploaded Product Photos (Recommended)**
   - In your Railway service → **Volumes** → **Add Volume** → set **Mount Path** to:
     ```text
     /app/data
     ```
   - Both SQLite (`/app/data/techvault.db`) and uploaded product photos (`/app/data/uploaded_files`) are stored inside `/app/data`, so they survive redeploys!

5. **Optional Environment Variables (Railway → Variables)**
   - `REFLEX_SECRET_KEY`: Set a random 32+ character secret string so sessions remain valid across restarts.
   - `REDIS_URL`: If you add Railway's 1-click **Redis** service, link `REDIS_URL=${{Redis.REDIS_URL}}` for scalable state management.
   - `LOG_LEVEL`: `INFO` (default) or `DEBUG`.

6. **Verify Deployment**
   - Visit `https://<your-app>.up.railway.app/api/health` to confirm `{"status": "healthy", "database": "connected"}`.
   - Open `https://<your-app>.up.railway.app/login` and register your Admin and Customer accounts!

---

## Option 2: Reflex Cloud Deployment

1. **Authenticate & Deploy**
   ```bash
   pip install -r requirements.txt
   reflex login
   reflex deploy
   ```
2. Verify health at `https://<your-app>.reflex.run/api/health`.

---

## Option 3: Self-Hosted Production with Docker Compose

The included [docker-compose.yml](docker-compose.yml) runs three coordinated services:
- **`backend`**: Reflex production backend (`reflex run --env prod --backend-only`) with persistent SQLite volume (`/app/data/techvault.db`).
- **`redis`**: Redis 7 state manager (`REDIS_URL=redis://redis:6379/0`).
- **`caddy`**: Reverse proxy serving the compiled static frontend and forwarding `/_event/*`, `/_reflex/*`, `/_upload/*`, `/api/*`, and `/ping` to the backend.

```bash
cp .env.example .env
docker compose up -d --build
curl http://localhost:8080/api/health
```

### Enabling HTTPS / TLS with Caddy (Self-Hosted)

Edit [Caddyfile](Caddyfile) and replace `:80` with your domain name (`inventory.yourdomain.com`). Caddy automatically provisions and renews Let's Encrypt TLS certificates.

---

## Observability & Logging

- **Health Endpoint (`GET /api/health`)**: Registered in `techvault/logging_config.py`. Verifies live database connectivity, reports tracked product count, environment, and UTC timestamp. Used by Railway healthchecks, Docker `HEALTHCHECK`, and the Admin Dashboard's async `httpx` health probe.
- **Structured Logging**: Configured via `LOG_LEVEL` (`INFO`, `DEBUG`, `WARNING`, `ERROR`) in `techvault/logging_config.py`.
