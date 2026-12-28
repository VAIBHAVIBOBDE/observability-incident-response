#!/usr/bin/env bash
# Breaks the local stack on purpose. Keep scripts/load.py running meanwhile.
set -euo pipefail
cd "$(dirname "$0")/.."

sql() { docker compose exec -T db psql -q -U taskapi -c "$1"; }

case "${1:-}" in
  app-down) docker compose stop app ;;
  db-down) docker compose stop db ;;
  db-lock)
    # A forgotten transaction holds a lock, so every other query must wait.
    docker compose exec -d db psql -U taskapi \
      -c "BEGIN; LOCK TABLE tasks IN ACCESS EXCLUSIVE MODE; SELECT pg_sleep(900);"
    ;;
  recover)
    docker compose up -d --wait db app
    sql "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE query LIKE '%LOCK TABLE tasks%' AND pid <> pg_backend_pid();"
    ;;
  *)
    echo "Usage: $0 app-down | db-down | db-lock | recover" >&2
    exit 1
    ;;
esac
echo "$(date +%H:%M:%S) $1 done. Write this time in your incident report."
