# indexing-system: working rules for Claude

Diploma project: indexing and search for Kazakh academic journals. Public repo (`nurzhqn0/indexing-system`, branch `main`).
- Registry: 243 Committee (КОКСНВО) journals, searched by name (`backend/app/search.py`).
- Article index: metadata of every paper from two OJS journals (Astana IT University; L.N. Gumilyov ENU Math/CS/Mechanics, `bulmathmc.enu.kz`), harvested over OAI-PMH.
- Search: Scopus-style advanced query; hybrid FTS + e5-small + Gemini Embedding 2 fused by RRF; author pages with Cyrillic/Latin unification; RAG answers with citations.

Focus is backend and AI. The frontend (`frontend/`, Vue 3) belongs to the teammate. Agents may build `docs/stages/F*.md` and `U*.md` with the teammate's consent, following `docs/design/MASTER.md`, `<script setup>`, and the `t` prop for i18n. The vitest guards in `frontend/src/` (`components/ui/ui.test.js`, `i18n/keys.test.js`, `styles/contrast.test.js`, `i18n/noEvalNames.test.js`) enforce the rest. Frontend stages don't edit `backend/`. When `docs/stages/F_api.md` disagrees with backend code, the code wins and the mismatch goes in the report.

## Commands
```
docker compose up -d                            # Postgres 16 + pgvector on :5433
cd backend && .venv/bin/python -m app.migrate   # apply new backend/sql/*.sql files
bash scripts/check.sh                           # the gate (see Workflow step 5)
cd backend && .venv/bin/python -m pytest -q     # backend only (db tests need docker)
cd backend && .venv/bin/uvicorn app.main:app --port 8000
cd frontend && npm run dev                      # Vite on :5173, proxies /api and /health to :8000
```
DSN: `DATABASE_URL`, default `postgresql://registry:registry@localhost:5433/registry`.
Secrets live in `.env` (`GEMINI_API_KEY`) and, on the VPS only, `deploy/.env`. Both are git-ignored. Never print or commit them. `backend/app/gemini.py:load_env()` lets `.env` override the shell environment unless `INDEXING_NO_DOTENV=1` (set by `backend/tests/conftest.py` and `backend/Dockerfile`).

## When to ask
The user authorized agents (2026-11-29) to commit, push, open PRs, review, and merge to `main` without asking. Ask first only where a revert does not undo the harm:
- Anything under `eval/` that feeds a reported number: `HYPOTHESES_*.md`, queries, qrels, labels, `eval/judging/` rater files.
- `frontend/` outside a consented F or U stage, or a response shape in `docs/stages/F_api.md`.
- `docs/REPORT.md`, `supplementary/`, and the paper paths under Rules.
- Anything that spends money or touches outside systems: a live OAI harvest or paid Gemini batch run nobody asked for, a destructive write to the `registry` database, any VPS step.

Workflow steps 2 and 8 add two more stop points. Everywhere else, pick the reading the spec supports, write it and the reading you rejected in the PR body, and proceed. The user corrects in review.

## Scope of a change
- Build what the goal and its done check need. Add no package (`backend/requirements.txt`, `frontend/package.json`), env var, endpoint, or flag that the spec or request does not name. A new endpoint goes in a `backend/app/routes_*.py` router, not in `backend/app/main.py`.
- If a simpler approach meets the goal, or the request conflicts with a rule here, say so in the PR body and build the simpler one.
- Match the surrounding style. Don't reformat or "improve" code next to your change.
- Every staged path traces to this DIP's goal. Bugs, dead code, or stale docs you notice elsewhere go in the PR body as follow-ups for their own DIP.
- Remove what your own change orphaned (imports, helpers, i18n keys, tests, fixtures), even on lines you did not edit. Pre-existing dead code stays unless cleanup is the goal (as in `docs/stages/U7.md`).
- deslop and no-comments act only on lines this diff wrote. Don't widen them to tidy the rest of a file.

## Workflow: one DIP, one PR
Model roles come from `~/.claude/rules/pstack-models.md`. Where `README.md` disagrees, this file wins.

1. **Ticket.** Pick or create a ticket on the [DIP board](https://indexing-system.youtrack.cloud/projects/DIP) in YouTrack first. Use its key to branch from an up-to-date `main` as `dip-<n>-<slug>` and prefix both the commit message and the PR title with `DIP-<n>:`.
2. **Spec.** Stage work has a spec in `docs/stages/` (index and naming in `docs/stages/README.md`; update its status row in the same PR). No falsifiable done check: **spec-interview** first. Features and fixes with a cheap test path: **tdd**, failing test first. A refactor keeps the same tests green before and after.
3. **Build.** Main session delegates to `nrzhn-stack:poteto-agent` (role line `feature, refactoring` or `bug-fix`). The brief names the goal and the check that proves it done: a spec Verification step, a failing test, or a command with its expected output. A stage spec's "Don't commit" binds that subagent only; the main session commits.
4. **Clean.** `/nrzhn-stack:deslop`, then **no-comments**.
5. **Gate.** On the cleaned tree, run `docker compose up -d`, then `bash scripts/check.sh`. `check.sh` fails on a skipped suite and prints `== <suite>: SKIPPED (<reason>)`. A run with `CHECK_ALLOW_SKIP=1` never counts as the gate. Then the main session runs the spec's Verification section itself. A fix after review reruns steps 4 and 5.
6. **Commit.** Message `DIP-<n>: <message>`. Stage explicit paths, never `git add -A` or `-f`. After staging, run `bash scripts/check_paths.sh`, the paper and secret path guard (it checks tracked and staged paths, so the gate's earlier run misses files not yet staged).
7. **PR.** `git push -u origin <branch>`, then `gh pr create --base main`. Title `DIP-<n>: <message>`, because the squash merge uses it as the commit subject. Body follows `.github/pull_request_template.md`: Goal, Assumptions, Follow-ups, Check output.
8. **Review.** **interrogate** (read-only reviewers) on the PR diff. Contested design: **arena**. Judge each finding on its merits. At most 2 fix rounds, then stop and ask the user.
9. **Merge.** Review has no open real findings and the gate is green on the final commit: `gh pr merge --squash --delete-branch`, then pull `main`. CI (`.github/workflows/gate.yml`, job `gate`) runs `scripts/check.sh` with `CHECK_SKIP_DB=1` on every PR; wait for it green first. CI cannot run the DB suite (no imported data in git), so paste a full local gate run with the DB up into the PR's Check output.
10. **Report.** What merged, the gate output, assumptions, follow-ups, anything skipped.

Never: push to `main` directly, force-push, skip hooks, merge on a failing check, merge a PR that touches paper or secret paths. The `pre-defense-*` and `final-pre-defense` tags are the user's: never create, move, or delete them.

## Deploy
Backend: the user's own VPS behind the shared nginx container `habit-tracker-nginx-1`, `qazcite.nurzhqn.com`. Frontend: Vercel, rewrites in `frontend/vercel.json`. Runbook: `deploy/README.md`; stage `docs/stages/D1.md`.
- A merge to `main` starts the `deploy` workflow after the gate is green. It waits until the user approves the `production` environment, then runs `deploy/cd.sh` on the VPS (`deploy/CD.md`). Never approve it for the user. The user runs every other VPS step by hand. Give the commands, don't run them on the server.
- Never restart or edit the other apps' containers on that VPS.
- API daily caps: `backend/app/ratelimit.py` (env `LIMIT_READ_PER_DAY`, `LIMIT_ASK_PER_DAY`, `LIMIT_ASK_GLOBAL_PER_DAY`). In-process counters: one uvicorn worker, reset on restart. `/health` is exempt.

## Rules
- **SQL**: parameterized only. `backend/tests/test_query_injection.py` covers the query builder.
- **Schema**: a change is a new `backend/sql/NNN_<name>.sql`. Never edit an applied file: `app.migrate` records filenames and skips them.
- **Embeddings**: compare a vector only with vectors from the same model (`article_emb_e5` with e5-small, `article_emb_gemini` with Gemini).
- **Tests**: no network calls. DB tests carry `@pytest.mark.db` and roll back. The registry re-import test truncates, so point `DATABASE_URL` at a database not named `registry` to run it (`backend/tests/test_import_articles.py`).
- **Harvesting**: only through the two polite clients, `backend/app/harvest/client.py` (tested in `backend/tests/test_harvest_client.py`) and `integration/enrichment/src/http.js`: ≥3 s between requests, 35 s timeout, 2 retries, SHA-256 of each body logged. Never store OAI admin e-mails. Raw XML goes to `data/raw/` (git-ignored).
- **Data**: only public article metadata (titles, abstracts, keywords, author names as published).
- **Evaluation integrity**:
  - Hypotheses and thresholds in `eval/HYPOTHESES_*.md` are fixed before any run. After results exist, a change is only a dated entry in its Change log, and the paper reports it.
  - Never tune on eval queries. Ranking and RAG parameters are not chosen by eval scores.
  - Paper and report numbers come only from `eval/results/*.json`. Eval scripts write new files there; stage them only in a DIP whose goal is that run.
  - AI-drafted queries and labels carry `"source": "ai_draft"` until the team reviews them.
  - Demo and UI examples never reuse names, queries or articles from `eval/`. `frontend/src/i18n/noEvalNames.test.js` enforces it.
- **Public repo**: paper and defence material stays out of git. The path list lives in `scripts/check_paths.sh`, which `check.sh` enforces. `.git/info/exclude` hides only the paths it lists (in `supplementary/`, just `submit final/` and the checklist PDF). It does not guard a new file elsewhere in `supplementary/`, a tracked file, or `git add -f`. The paper builder holds author e-mails.
- **Disk** is tight. Run `df -h` before heavy work. No extra local models.
