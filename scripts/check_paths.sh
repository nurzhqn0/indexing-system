#!/usr/bin/env bash
# Paper/secret path guard. The single source of truth for what must stay out of git.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 1

is_blocked() {
  case "$1" in
    supplementary/KOKSNVO_list_2026-09-15.xlsx) return 1 ;;
    docs/paper/* | data/paper_figs/* | supplementary/* | .agents/*) return 0 ;;
    scripts/build_final_paper.py | scripts/paper_refs.json | docs/demo_script.md) return 0 ;;
    .env.example | *.env.example) return 1 ;;
    .env | *.env | .env.* | *.env.*) return 0 ;;
  esac
  return 1
}

bad=()
while IFS= read -r -d '' p; do
  [ -n "$p" ] && is_blocked "$p" && bad+=("$p")
done < <({ git ls-files -z; git diff --cached --name-only -z --diff-filter=d; } | sort -zu)

branch="$(git rev-parse --abbrev-ref HEAD 2>/dev/null)"
if [ "$branch" != "main" ]; then
  if base="$(git merge-base HEAD main 2>/dev/null || git merge-base HEAD origin/main 2>/dev/null)"; then
    if { git diff --name-only --no-renames "$base"; git diff --cached --name-only --no-renames "$base"; git ls-files --others --exclude-standard; } | grep -qx 'docs/lit/references.bib'; then
      bad+=("docs/lit/references.bib (edited relative to main)")
    fi
  else
    bad+=("(no main or origin/main to compare docs/lit/references.bib against)")
  fi
fi

if [ "${#bad[@]}" -gt 0 ]; then
  echo "paper/secret path guard: forbidden paths:"
  printf '  %s\n' "${bad[@]}"
  exit 1
fi
