#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/services/api:$PWD"
exec uvicorn nexus.main:app --host 127.0.0.1 --port 8000
