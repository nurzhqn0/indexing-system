#!/usr/bin/env bash
! git diff --quiet "$1" "$2" -- backend ':!backend/tests' deploy/docker-compose.prod.yml 2>/dev/null
