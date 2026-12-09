#!/usr/bin/env bash
# The gate. A skipped suite fails it. CHECK_ALLOW_SKIP=1 allows skips for a quick local run; that run is never the gate.
# CHECK_SKIP_DB=1 (CI only) skips just the DB suite; every other skip still fails.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/backend/.venv/bin/python"
status=0

skip() {
  echo "== $1: SKIPPED ($2)"
  [ "${CHECK_ALLOW_SKIP:-}" = "1" ] || status=1
}

echo "== paper/secret path guard"
bash "$ROOT/scripts/check_paths.sh" || status=1

cd "$ROOT/backend" || exit 1
if "$PY" -c "import psycopg,sys; psycopg.connect('${DATABASE_URL:-postgresql://registry:registry@localhost:5433/registry}', connect_timeout=2).close()" 2>/dev/null; then
  echo "== pytest (unit + db)"
  "$PY" -m pytest -q || status=1
elif [ "${CHECK_SKIP_DB:-}" = "1" ]; then
  echo "== pytest (db tests): SKIPPED by CHECK_SKIP_DB=1 (CI has no imported registry or article data; run the full gate locally)"
  echo "== pytest (unit only)"
  "$PY" -m pytest -q -m "not db" || status=1
else
  skip "pytest (db tests)" "database not reachable"
  echo "== pytest (unit only)"
  "$PY" -m pytest -q -m "not db" || status=1
fi

if command -v node >/dev/null && [ -d "$ROOT/integration/enrichment/node_modules" ]; then
  echo "== node tests (enrichment)"
  (cd "$ROOT/integration/enrichment" && node --test test/*.test.js) || status=1
else
  skip "node tests (enrichment)" "node or integration/enrichment/node_modules missing"
fi

if command -v npm >/dev/null && [ -d "$ROOT/frontend/node_modules" ]; then
  echo "== frontend build"
  (cd "$ROOT/frontend" && npm run build --silent >/dev/null) || { echo "frontend build FAILED"; status=1; }
  if [ -x "$ROOT/frontend/node_modules/.bin/vitest" ]; then
    echo "== frontend unit tests (vitest)"
    (cd "$ROOT/frontend" && ./node_modules/.bin/vitest run) || status=1
  elif grep -q '"test"' "$ROOT/frontend/package.json"; then
    echo "== frontend tests FAILED: package.json has a test script but node_modules/.bin/vitest is missing"
    status=1
  fi
else
  skip "frontend" "npm or frontend/node_modules missing"
fi

exit $status
