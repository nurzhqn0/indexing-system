#!/usr/bin/env bash
# Run before every stage report. Unit tests always; db tests only when Postgres is reachable.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/backend/.venv/bin/python"
status=0

cd "$ROOT/backend" || exit 1
if "$PY" -c "import psycopg,sys; psycopg.connect('${DATABASE_URL:-postgresql://registry:registry@localhost:5433/registry}', connect_timeout=2).close()" 2>/dev/null; then
  echo "== pytest (unit + db)"
  "$PY" -m pytest -q || status=1
else
  echo "== pytest (unit only; database not reachable)"
  "$PY" -m pytest -q -m "not db" || status=1
fi

if command -v node >/dev/null && [ -d "$ROOT/integration/enrichment/node_modules" ]; then
  echo "== node tests (enrichment)"
  (cd "$ROOT/integration/enrichment" && node --test test/*.test.js) || status=1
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
  echo "== frontend: skipped (npm or node_modules missing)"
fi

exit $status
