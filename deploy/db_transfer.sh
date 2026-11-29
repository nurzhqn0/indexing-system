#!/usr/bin/env bash
# Copy the local database (registry, articles, embeddings, authors) to the VPS.
# Safe to rerun: pg_restore --clean drops each object before recreating it.
#   bash deploy/db_transfer.sh user@host [remote_repo_dir]
set -euo pipefail
HOST="${1:?usage: db_transfer.sh user@host [remote_repo_dir]}"
DIR="${2:-indexing-system}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DUMP="$(mktemp -t registry-dump)"
trap 'rm -f "$DUMP"' EXIT

(cd "$ROOT" && docker compose exec -T db pg_dump -U registry -Fc registry) > "$DUMP"
echo "dump: $(du -h "$DUMP" | cut -f1)"
scp -q "$DUMP" "$HOST:/tmp/registry.dump"
ssh "$HOST" "cd $DIR && docker compose -f deploy/docker-compose.prod.yml exec -T db \
  pg_restore -U registry -d registry --clean --if-exists --no-owner < /tmp/registry.dump; rc=\$?; rm -f /tmp/registry.dump; exit \$rc"
ssh "$HOST" "cd $DIR && docker compose -f deploy/docker-compose.prod.yml exec -T db \
  psql -U registry -d registry -tAc 'SELECT (SELECT count(*) FROM journals), (SELECT count(*) FROM articles), (SELECT count(*) FROM author_variants)'"
