#!/usr/bin/env bash
set -euo pipefail

RUNTIME_DIR="${BACHATSETU_RUNTIME_DIR:-/tmp/bachatsetu_runtime}"
mkdir -p "$RUNTIME_DIR/data"

if command -v samyama >/dev/null 2>&1; then
  echo "[bachatsetu] Starting pure-Rust Samyama Graph engine on 127.0.0.1:8080..."
  samyama --data-dir "$RUNTIME_DIR/data" --http-port 8080 >/tmp/samyama.log 2>&1 &
  for _ in $(seq 1 30); do
    if python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/api/status', timeout=1)" >/dev/null 2>&1; then
      echo "[bachatsetu] Samyama Graph healthy!"
      break
    fi
    sleep 0.3
  done
fi

mkdir -p "$RUNTIME_DIR/cache"
if [ -f /app/data/sarvam_api_cache.sqlite3 ] && [ ! -f "$RUNTIME_DIR/cache/sarvam_api_cache.sqlite3" ]; then
  cp /app/data/sarvam_api_cache.sqlite3 "$RUNTIME_DIR/cache/sarvam_api_cache.sqlite3"
fi
export BACHATSETU_CACHE_DB="$RUNTIME_DIR/cache/sarvam_api_cache.sqlite3"

exec uvicorn app:app --host 0.0.0.0 --port "${PORT:-7860}" --workers 1
