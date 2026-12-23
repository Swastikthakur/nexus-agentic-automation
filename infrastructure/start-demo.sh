#!/usr/bin/env bash
set -euo pipefail
uvicorn nexus.main:app --host 127.0.0.1 --port 8000 &
api=$!
trap 'kill "$api" 2>/dev/null || true' EXIT
ready=0
for i in {1..45}; do
  if python -c 'import urllib.request; urllib.request.urlopen("http://127.0.0.1:8000/ready",timeout=2)' >/dev/null 2>&1; then ready=1; break; fi
  sleep 1
done
if [[ "$ready" != 1 ]]; then echo "Database or API startup failed" >&2; exit 1; fi
PORT="${PORT:-10000}" node /app/web/server.js
