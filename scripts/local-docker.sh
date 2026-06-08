#!/usr/bin/env bash
set -euo pipefail

COMMAND="${1:-up}"

ensure_env() {
  if [[ ! -f .env ]]; then
    cp .env.example .env
    echo "Created .env from .env.example. Update secrets before production use."
  fi
}

port_in_use() {
  local port="$1"
  python3 - "$port" <<'PY'
import socket
import sys

port = int(sys.argv[1])
sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.settimeout(0.25)
try:
    sys.exit(0 if sock.connect_ex(("127.0.0.1", port)) == 0 else 1)
finally:
    sock.close()
PY
}

choose_api_port() {
  if [[ -n "${API_PORT:-}" ]]; then
    export API_PORT
    return
  fi

  local current_port
  current_port="$(docker compose port api 8000 2>/dev/null | awk -F: 'END {print $NF}' || true)"
  if [[ -n "$current_port" ]]; then
    export API_PORT="$current_port"
    return
  fi

  for candidate in 8000 8001 8002 8003 8004 8005; do
    if ! port_in_use "$candidate"; then
      export API_PORT="$candidate"
      return
    fi
  done

  echo "No free API port found in 8000-8005. Run with API_PORT=8010 $0 $COMMAND"
  exit 1
}

case "$COMMAND" in
  up)
    ensure_env
    choose_api_port
    docker compose up --build -d
    docker compose exec api alembic upgrade head
    docker compose exec api python -m scripts.seed
    echo
    echo "API:     http://localhost:${API_PORT}"
    echo "Web UI:  http://localhost:${API_PORT}/app"
    echo "Docs:    http://localhost:${API_PORT}/docs"
    echo "Health:  http://localhost:${API_PORT}/health"
    ;;
  migrate)
    ensure_env
    docker compose exec api alembic upgrade head
    ;;
  seed)
    ensure_env
    docker compose exec api python -m scripts.seed
    ;;
  logs)
    docker compose logs -f api
    ;;
  down)
    docker compose down
    ;;
  reset)
    ensure_env
    choose_api_port
    docker compose down -v
    docker compose up --build -d
    docker compose exec api alembic upgrade head
    docker compose exec api python -m scripts.seed
    echo
    echo "API:     http://localhost:${API_PORT}"
    echo "Web UI:  http://localhost:${API_PORT}/app"
    echo "Docs:    http://localhost:${API_PORT}/docs"
    ;;
  *)
    echo "Usage: $0 {up|migrate|seed|logs|down|reset}"
    exit 1
    ;;
esac
