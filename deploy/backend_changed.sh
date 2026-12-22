#!/usr/bin/env bash
commits=$(git rev-list --count "$2" "^$1" -- backend ':!backend/tests' deploy/docker-compose.prod.yml 2>/dev/null)
# An unknown base gives no count and must read as changed.
[ "$commits" != 0 ]
