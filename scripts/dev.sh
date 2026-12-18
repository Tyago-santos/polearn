#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

if [[ ! -x "$BACKEND_DIR/.venv/bin/uvicorn" ]]; then
  echo "Dependências do backend ausentes. Rode: make setup" >&2
  exit 1
fi

if [[ ! -d "$FRONTEND_DIR/node_modules" ]]; then
  echo "Dependências do frontend ausentes. Rode: make setup" >&2
  exit 1
fi

pids=()
cleanup() {
  for pid in "${pids[@]:-}"; do
    kill "$pid" 2>/dev/null || true
  done
}
trap cleanup EXIT INT TERM

(
  cd "$BACKEND_DIR"
  exec .venv/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 3333
) &
pids+=("$!")

(
  cd "$FRONTEND_DIR"
  exec npm run dev
) &
pids+=("$!")

wait
