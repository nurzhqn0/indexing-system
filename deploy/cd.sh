#!/usr/bin/env bash
# Its output is public in the Actions log, so never print container logs or .env here.
set -euo pipefail
cd "$(dirname "$0")/.."
URL=https://qazcite.nurzhqn.com
COMPOSE=(docker compose -f deploy/docker-compose.prod.yml)
GOOD_FILE=.git/cd-good
LOG=.git/cd.log

die() { echo "deploy: $*" >&2; exit 1; }

last_good() {
  local id image
  if [ -s "$GOOD_FILE" ]; then cat "$GOOD_FILE"; return; fi
  id=$("${COMPOSE[@]}" ps -aq qazcite-api)
  [ -n "$id" ] || die "qazcite-api does not exist, run Part 2 of deploy/README.md first"
  image=$(docker inspect -f '{{.Config.Image}}' "$id")
  echo "${image#indexing-api:}"
}

deploy() {
  local sha=$1 good new free_gb
  git fetch -q origin main
  git merge-base --is-ancestor "$sha" origin/main || die "$sha is not on main"
  [ "$(git branch --show-current)" = main ] || die "the VPS checkout is not on main"
  git merge -q --ff-only "$sha"
  [ "$(git rev-parse HEAD)" = "$sha" ] || die "the VPS is already at a newer commit, approve the newest run"
  [ -z "$(git status --porcelain -- backend deploy)" ] || die "backend/ or deploy/ has local edits on the VPS"

  good=$(last_good)
  git rev-parse -q --verify "$good^{commit}" >/dev/null || die "the running image tag '$good' is not a commit"
  new=$(git rev-parse --short HEAD)

  if ! bash deploy/backend_changed.sh "$good" HEAD; then
    echo "deploy: backend unchanged since $good"
    GIT_SHA=$good "${COMPOSE[@]}" up -d --no-build --remove-orphans
    bash deploy/smoke.sh "$URL"
    echo "$good" > "$GOOD_FILE"
    return
  fi

  free_gb=$(($(df -Pk "$(docker info -f '{{.DockerRootDir}}')" | awk 'NR==2 {print $4}') / 1048576))
  [ "$free_gb" -ge 5 ] || die "only ${free_gb} GB free, not building"

  echo "deploy: $good -> $new"
  export GIT_SHA=$new
  "${COMPOSE[@]}" build qazcite-api

  mkdir -p ~/backups
  (umask 077; "${COMPOSE[@]}" exec -T db pg_dump -U registry -Fc registry \
    > ~/backups/pre-deploy.partial)
  mv ~/backups/pre-deploy.partial ~/backups/pre-deploy-"$(date +%Y%m%d-%H%M%S)-$good".dump
  "${COMPOSE[@]}" run --rm -T --no-deps qazcite-api python -m app.migrate

  echo "$good" > "$GOOD_FILE"
  if "${COMPOSE[@]}" up -d --remove-orphans && bash deploy/smoke.sh "$URL"; then
    echo "$good" > .prev_sha
    echo "$new" > "$GOOD_FILE"
    echo "deploy: $new is live"
  else
    echo "deploy: $new failed, going back to $good" >&2
    git show "$good:deploy/docker-compose.prod.yml" \
      | GIT_SHA=$good docker compose --project-directory deploy -f - up -d --no-build --remove-orphans
    bash <(git show "$good:deploy/smoke.sh") "$URL" || die "the rollback to $good also fails the smoke test"
    die "$new was rolled back, $good is live"
  fi

  # Never "docker system prune" here: other apps share this server.
  ls -1t ~/backups/pre-deploy-*.dump | tail -n +6 | xargs -r rm --
  docker image ls indexing-api --format '{{.Tag}}' | tail -n +4 | grep -vxF -e "$good" -e "$new" \
    | xargs -r -I{} docker image rm indexing-api:{} || true
}

main() {
  local sha="${SSH_ORIGINAL_COMMAND:-${1:-}}" pid rc=0
  [[ "$sha" =~ ^[0-9a-f]{40}$ ]] || die "expected one full commit SHA"
  exec 9>.git/cd.lock
  flock -w 1200 9 || die "another deploy is still running"

  # The deploy writes to a file, so a dropped SSH session can't kill it before the rollback.
  trap '' HUP
  deploy "$sha" > "$LOG" 2>&1 < /dev/null &
  pid=$!
  tail -n +1 -f --pid="$pid" "$LOG" || true
  wait "$pid" || rc=$?
  exit "$rc"
}

main "$@"
exit
