# Deploy runbook

Two hosts. The FastAPI backend and Postgres run with Docker Compose behind Caddy on a VPS. The Vue frontend runs on Vercel and sends `/api/*` and `/health` to the VPS through the rewrites in `frontend/vercel.json`. The stages and their checks are in `docs/stages/D1.md`.

The backend has no preview environment, so smoke it on its own origin before the frontend moves. The backend must be live before the first frontend deploy, because the frontend calls it through the rewrites.

Run every command from the repo root. `$VPS` is the SSH target, such as `deploy@203.0.113.7`. `$API` is `https://<API_DOMAIN>`.

## Preflight

Read-only. Each line prints PASS or FAIL.

```bash
test -z "$(git status --porcelain)" && echo "PASS clean tree" || echo "FAIL dirty tree"
test "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)" && echo "PASS HEAD is origin/main" || echo "FAIL HEAD is not origin/main"
bash scripts/check.sh >/dev/null && echo "PASS check.sh" || echo "FAIL check.sh"
ssh -o BatchMode=yes "$VPS" 'docker compose version >/dev/null' && echo "PASS vps docker" || echo "FAIL vps docker"
ssh "$VPS" 'cd indexing-system && for k in POSTGRES_PASSWORD GEMINI_API_KEY API_DOMAIN; do grep -q "^$k=." deploy/.env && echo "PASS env $k" || echo "FAIL env $k"; done'
grep -q API_DOMAIN frontend/vercel.json && echo "FAIL vercel.json still has the API_DOMAIN placeholder" || echo "PASS vercel.json destination set"
vercel --version >/dev/null && vercel whoami >/dev/null && echo "PASS vercel cli" || echo "FAIL vercel cli"
test -f frontend/.vercel/project.json && echo "PASS vercel linked" || echo "FAIL vercel not linked (run: cd frontend && vercel link)"
```

Migrations. The schema arrives with the database dump from `deploy/db_transfer.sh`. A later schema change runs on the VPS as `docker compose -f deploy/docker-compose.prod.yml exec api python -m app.migrate`. Check the stage spec to see whether it is reversible before you run it.

## Deploy

Backend, on the VPS. The first command saves the current image tag for rollback.

```bash
ssh "$VPS" 'cd indexing-system && docker image ls indexing-api --format "{{.Tag}}" | head -1 > .prev_sha; git pull --ff-only && GIT_SHA=$(git rev-parse --short HEAD) docker compose -f deploy/docker-compose.prod.yml up -d --build && git rev-parse --short HEAD'
```

First deploy only. Copy the data after the stack is up with `bash deploy/db_transfer.sh "$VPS"`. It prints the journal, article, and author-variant counts. They must match the local database.

Smoke the backend with `$API` before you deploy the frontend.

Frontend, on Vercel. Deploy a preview, smoke it, then promote that exact preview:

```bash
cd frontend
PREVIEW=$(vercel deploy)
bash ../deploy/smoke.sh "$PREVIEW"
vercel promote "$PREVIEW"
```

## Smoke

`bash deploy/smoke.sh <base-url>` checks `/health` (article count above zero), `/api/search`, and `/api/articles/search`. It retries each check 5 times with a growing wait, because the first e5 query downloads and loads the model. Exit code 0 means every check passed.

Run it against `$API`, the preview URL, and the production URL. Then open the production URL in a browser. Run one search in the Articles tab and one Ask question. Ask calls Gemini and can take up to 45 seconds, so check that it stays under the Vercel rewrite time limit.

## Rollback

Backend. Start the image of the previous release without rebuilding:

```bash
ssh "$VPS" 'cd indexing-system && GIT_SHA=$(cat .prev_sha) docker compose -f deploy/docker-compose.prod.yml up -d --no-build api'
```

`.prev_sha` on the VPS holds the previous tag, and `docker image ls indexing-api` lists all tags. A rollback does not undo a database restore or a migration. Run `pg_dump -Fc` on the VPS before either one.

Frontend. Find the previous production deployment with `vercel ls --environment production`. It is the second row. Flags differ across CLI versions, so check `vercel ls --help`. Run `vercel rollback <previous-url>`. To undo the rollback, run `vercel promote <url>`. A rollback does not change Vercel env vars or `vercel.json` in git.

## Evidence

For each release, write `.deploys/<yyyy-mm-dd-hhmm>.md`. The folder is git-ignored. Record the deployed SHA, the backend origin, the preview and production URLs, the smoke output for each, the time from `git pull` to the production smoke PASS, and whether a rollback ran.
