#!/usr/bin/env sh
set -eu

# Ensure persistent data & uploaded product photo directories exist
mkdir -p /app/data/uploaded_files

# Link uploaded_files inside /app to persistent /app/data/uploaded_files
if [ ! -L /app/uploaded_files ]; then
    rm -rf /app/uploaded_files
    ln -s /app/data/uploaded_files /app/uploaded_files
fi

export PORT="${PORT:-8080}"
export DATABASE_URL="${DATABASE_URL:-sqlite:////app/data/techvault.db}"
export APP_ENV="${APP_ENV:-production}"
export LOG_LEVEL="${LOG_LEVEL:-INFO}"

# Start Reflex production backend on internal loopback port 8000
reflex run --env prod --backend-only --backend-host 127.0.0.1 --backend-port 8000 &
BACKEND_PID=$!

# Wait briefly until backend responds on /api/health (up to 45s)
i=0
while [ "$i" -lt 45 ]; do
    if curl -fsS http://127.0.0.1:8000/api/health >/dev/null 2>&1; then
        echo "TechVault backend is healthy on 127.0.0.1:8000"
        break
    fi
    if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
        echo "TechVault backend exited unexpectedly!" >&2
        exit 1
    fi
    i=$((i + 1))
    sleep 1
done

# Start Caddy on Railway's public $PORT
caddy run --config /etc/caddy/Caddyfile --adapter caddyfile &
CADDY_PID=$!

# Forward termination signals cleanly
trap 'kill "$CADDY_PID" "$BACKEND_PID" 2>/dev/null || true; exit 0' INT TERM

# Exit container if either process terminates so Railway can restart it
while kill -0 "$BACKEND_PID" 2>/dev/null && kill -0 "$CADDY_PID" 2>/dev/null; do
    sleep 2
done

kill "$CADDY_PID" "$BACKEND_PID" 2>/dev/null || true
exit 1

