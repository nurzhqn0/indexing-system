#!/usr/bin/env bash
# Smoke-test a deployed origin: backend directly, or the Vercel frontend through its rewrites.
#   bash deploy/smoke.sh https://qazcite.nurzhqn.com
#   bash deploy/smoke.sh https://maqala.nurzhqn.com   (Vercel production domain)
set -uo pipefail
BASE="${1:?usage: smoke.sh <base-url>}"
fail=0

check() {  # name, path, jq-free grep pattern the body must contain
  local body code
  for i in 1 2 3 4 5; do
    body=$(curl -sS -m 60 -w '\n%{http_code}' "$BASE$2") && code=${body##*$'\n'} && body=${body%$'\n'*}
    [ "${code:-0}" = 200 ] && break
    sleep $((i * 5))
  done
  if [ "${code:-0}" = 200 ] && grep -q "$3" <<<"$body"; then echo "PASS $1"; else echo "FAIL $1 (HTTP ${code:-none})"; fail=1; fi
}

check health        "/health"                                   '"articles":[1-9]'
check registry      "/api/search?q=astana&limit=3"              '"results":\[{'
check articles      "/api/articles/search?q=machine%20learning" '"results":\[{'
exit $fail
