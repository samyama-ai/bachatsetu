#!/usr/bin/env bash
set -euo pipefail

RUNTIME_DIR="${BACHATSETU_RUNTIME_DIR:-/tmp/bachatsetu_runtime}"
mkdir -p "$RUNTIME_DIR/data" "$RUNTIME_DIR/cache"

if command -v samyama >/dev/null 2>&1; then
  echo "[bachatsetu] Starting pure-Rust Samyama Graph v1.18.0 (HNSW + CSR) on 127.0.0.1:8080..."
  /usr/local/bin/samyama --host 127.0.0.1 --data-path "$RUNTIME_DIR/data" >/tmp/samyama.log 2>&1 &
  for _ in $(seq 1 40); do
    if python3 -c "import urllib.request; assert b'healthy' in urllib.request.urlopen('http://127.0.0.1:8080/api/status', timeout=1.5).read()" >/dev/null 2>&1; then
      echo "[bachatsetu] Pure-Rust Samyama Graph v1.18.0 healthy on 127.0.0.1:8080!"
      break
    fi
    sleep 0.25
  done
fi

if [ -f /app/data/sarvam_api_cache.sqlite3 ] && [ ! -f "$RUNTIME_DIR/cache/sarvam_api_cache.sqlite3" ]; then
  cp /app/data/sarvam_api_cache.sqlite3 "$RUNTIME_DIR/cache/sarvam_api_cache.sqlite3"
fi
export BACHATSETU_CACHE_DB="$RUNTIME_DIR/cache/sarvam_api_cache.sqlite3"

exec uvicorn app:app --host 0.0.0.0 --port "${PORT:-7860}" --workers 1
