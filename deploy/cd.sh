#!/usr/bin/env bash
# Its output is public in the Actions log, so never print container logs or .env here.
set -euo pipefail
cd "$(dirname "$0")/.."
URL=https://qazcite.nurzhqn.com
COMPOSE=(docker compose -f deploy/docker-compose.prod.yml)

die() { echo "deploy: $*" >&2; exit 1; }

main() {
  local sha="${SSH_ORIGINAL_COMMAND:-${1:-}}" id old new free_gb
  [[ "$sha" =~ ^[0-9a-f]{40}$ ]] || die "expected one full commit SHA"

  exec 9>.git/cd.lock
  flock -w 1200 9 || die "another deploy is still running"

  git fetch -q origin main
  git merge-base --is-ancestor "$sha" origin/main || die "$sha is not on main"
  [ "$(git branch --show-current)" = main ] || die "the VPS checkout is not on main"
  git merge -q --ff-only "$sha"
  new=$(git rev-parse --short HEAD)

  id=$("${COMPOSE[@]}" ps -aq qazcite-api)
  [ -n "$id" ] || die "qazcite-api does not exist, run Part 2 of deploy/README.md first"
  old=$(docker inspect -f '{{.Config.Image}}' "$id")
  old=${old#indexing-api:}

  if git diff --quiet "$old" HEAD -- backend ':!backend/tests' deploy/docker-compose.prod.yml 2>/dev/null; then
    echo "deploy: backend unchanged since $old, smoke test only"
    bash deploy/smoke.sh "$URL"
    return
  fi

  free_gb=$(($(df -Pk "$(docker info -f '{{.DockerRootDir}}')" | awk 'NR==2 {print $4}') / 1048576))
  [ "$free_gb" -ge 5 ] || die "only ${free_gb} GB free, not building"

  echo "deploy: $old -> $new"
  export GIT_SHA=$new
  "${COMPOSE[@]}" build qazcite-api

  mkdir -p ~/backups
  (umask 077; "${COMPOSE[@]}" exec -T db pg_dump -U registry -Fc registry \
    > ~/backups/pre-deploy-"$(date +%Y%m%d-%H%M%S)-$old".dump)
  "${COMPOSE[@]}" run --rm -T --no-deps qazcite-api python -m app.migrate

  echo "$old" > .prev_sha
  if "${COMPOSE[@]}" up -d --remove-orphans && bash deploy/smoke.sh "$URL"; then
    echo "deploy: $new is live"
  else
    echo "deploy: $new failed, going back to $old" >&2
    GIT_SHA=$old "${COMPOSE[@]}" up -d --no-build qazcite-api
    bash deploy/smoke.sh "$URL" || die "the rollback to $old also fails the smoke test"
    die "$new was rolled back, $old is live"
  fi

  # Never "docker system prune" here: other apps share this server.
  ls -1t ~/backups/pre-deploy-*.dump | tail -n +6 | xargs -r rm --
  docker image ls indexing-api --format '{{.Tag}}' | tail -n +4 | grep -vxF -e "$old" -e "$new" \
    | xargs -r -I{} docker image rm indexing-api:{} || true
}

main "$@"
exit
