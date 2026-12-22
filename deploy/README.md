# Deploy by hand

The backend (Postgres with pgvector and FastAPI) runs with Docker Compose on your VPS, behind the nginx container that already serves habit-flow and the mp4 transcriber. The Vue frontend runs on Vercel and sends `/api/*` and `/health` to `https://qazcite.nurzhqn.com` through the rewrites in `frontend/vercel.json`. The stages and their checks are in `docs/stages/D1.md`.

Do the parts in order. Part 3 must pass before Part 4, because the frontend calls the backend.

Commands marked **[laptop]** run on your Mac from the repo root. Commands marked **[vps]** run over SSH on the server.

The new stack touches your existing apps in two places only: the `qazcite-api` container joins the `habit-tracker_default` network, and you add one `server` block to `nginx.conf`. Docker, ports 80 and 443, and the firewall are already set up. Your existing containers are not restarted. nginx only gets a graceful reload, after `nginx -t` passes.

## Part 1. Prepare the VPS (once)

1. **DNS.** At your DNS provider, add an A record `qazcite` that points to the VPS IP. Check it from the laptop with `dig +short qazcite.nurzhqn.com`. It must print the VPS IP. If the VPS is on Google Cloud, the firewall rules for 80 and 443 already exist, because your other sites use them.

2. **[vps]** Clone the repo next to your other projects.
   ```bash
   sudo mkdir /var/www/indexing-system && sudo chown $USER: /var/www/indexing-system
   git clone https://github.com/nurzhqn0/indexing-system.git /var/www/indexing-system
   cd /var/www/indexing-system/deploy
   cp .env.example .env && chmod 600 .env
   nano .env
   ```
   Set `POSTGRES_PASSWORD` (a long random string, for example from `openssl rand -hex 24`) and `GEMINI_API_KEY`. `.env` is git-ignored. Never paste its values into chat or commits.

3. **[vps]** Check that the network the nginx container uses exists.
   ```bash
   docker network ls --format '{{.Name}}' | grep -x habit-tracker_default
   ```
   If it prints nothing, the habit-tracker stack is down and the `qazcite-api` container can't start. Start habit-tracker first. If you run `docker compose down` in the habit-tracker folder later, this network disappears. Run `up -d` again here after that.

## Part 2. Start the backend

**[vps]**
```bash
cd /var/www/indexing-system
GIT_SHA=$(git rev-parse --short HEAD) docker compose -f deploy/docker-compose.prod.yml up -d --build --remove-orphans
docker compose -f deploy/docker-compose.prod.yml ps
```
The first build takes several minutes. `db` must show `healthy` and `qazcite-api` must show `running`. If `qazcite-api` restarts in a loop, read `docker compose -f deploy/docker-compose.prod.yml logs qazcite-api`. The API publishes no host port, so it can't clash with your other apps.

## Part 3. Load the data, add the HTTPS route, smoke the backend

1. **[laptop]** Start your local db (`docker compose up -d db`, with Docker running), then copy the data.
   ```bash
   bash deploy/db_transfer.sh myrzanizimbetov@<vps-ip> /var/www/indexing-system
   ```
   It prints three counts. They must be `243|444|1121` (journals, articles, author variants), the same as local. Running it again is safe, because `pg_restore --clean` replaces each object.

   Without the script, by hand:
   ```bash
   docker compose exec -T db pg_dump -U registry -Fc registry > /tmp/registry.dump        # laptop
   scp /tmp/registry.dump myrzanizimbetov@<vps-ip>:/tmp/registry.dump                     # laptop
   cd /var/www/indexing-system && docker compose -f deploy/docker-compose.prod.yml exec -T db \
     pg_restore -U registry -d registry --clean --if-exists --no-owner < /tmp/registry.dump   # vps
   ```

2. **[vps]** Check the API from inside the nginx network before you touch nginx.
   ```bash
   docker exec habit-tracker-nginx-1 wget -qO- http://qazcite-api:8000/health
   ```
   It must print JSON with `"status":"ok"` and `"articles":444`. If it can't resolve `qazcite-api`, the `qazcite-api` container is not on `habit-tracker_default`.

3. **[vps]** Get the certificate. This uses a DNS challenge, so nginx stays up and you change nothing on port 80.
   ```bash
   sudo certbot certonly --manual --preferred-challenges dns -d qazcite.nurzhqn.com
   ```
   Certbot prints a TXT record for `_acme-challenge.qazcite.nurzhqn.com`. Add it at your DNS provider, wait a minute, check it with `dig +short TXT _acme-challenge.qazcite.nurzhqn.com`, then press Enter in certbot.

   Copy the files the way your other sites do, and match their permissions.
   ```bash
   ls -l /var/www/habit-tracker/nginx/certs
   sudo cp /etc/letsencrypt/live/qazcite.nurzhqn.com/fullchain.pem /var/www/habit-tracker/nginx/certs/qazcite_fullchain.pem
   sudo cp /etc/letsencrypt/live/qazcite.nurzhqn.com/privkey.pem /var/www/habit-tracker/nginx/certs/qazcite_privkey.pem
   sudo chmod 600 /var/www/habit-tracker/nginx/certs/qazcite_privkey.pem
   ```
   Copies don't renew on their own. A manual DNS certificate does not renew automatically either. Put the expiry date in your calendar (about 60 days from now). To renew, repeat this step and then reload nginx. If you want it automatic later, switch to a DNS plugin for your provider, and tell me which provider.

4. **[vps]** Add the nginx route. Back up first, then paste the two `server` blocks from `deploy/nginx-qazcite.conf` inside the `http { }` block, after the last existing `server` block.
   ```bash
   cp /var/www/habit-tracker/nginx/nginx.conf /var/www/habit-tracker/nginx/nginx.conf.bak-$(date +%F)
   nano /var/www/habit-tracker/nginx/nginx.conf
   docker exec habit-tracker-nginx-1 nginx -t
   ```
   Reload only if the test prints `syntax is ok` and `test is successful`.
   ```bash
   docker exec habit-tracker-nginx-1 nginx -s reload
   ```
   If the test fails, restore the backup with `cp` and don't reload. Nothing changed for the other sites, because nginx keeps running with its old config until a reload succeeds.

5. **[laptop]** Smoke the public origin.
   ```bash
   bash deploy/smoke.sh https://qazcite.nurzhqn.com
   ```
   Three PASS lines and exit code 0. The first article search loads the e5 model and can be slow, and the script retries 5 times with a growing wait. Also open `https://habitflow.devhouse.kz` and `https://muallim.nurzhqn.com` once to confirm they still load.

## Part 4. Deploy the frontend on Vercel

`frontend/vercel.json` already points at `qazcite.nurzhqn.com`.

1. Create the project. In the Vercel dashboard, import the GitHub repo, set **Root Directory** to `frontend`, framework **Vite**, build command `npm run build`, output `dist`. Or from the CLI: `cd frontend && vercel link`.
2. Push to GitHub. Vercel builds a preview for the push. You can also run `cd frontend && vercel deploy` and note the preview URL.
3. **[laptop]** Smoke the preview.
   ```bash
   bash deploy/smoke.sh <preview-url>
   ```
4. Open the preview in a browser. Run one search in the Articles tab and one Ask question. Ask calls Gemini and can take up to 45 seconds. If Vercel cuts it off, see Open risks in `docs/stages/D1.md`.
5. Promote it to production: `vercel promote <preview-url>`, or use **Promote to Production** in the dashboard. Then run `bash deploy/smoke.sh <production-url>` once more.

## Part 5. Before you share the link

- Set a daily quota on the Gemini key in Google AI Studio. Every `/api/ask` call spends it.
- Daily caps are on by default, counted per client IP per UTC day: 1000 reads, 20 `/api/ask`, and 500 `/api/ask` across all clients. Over the cap the API returns 429 with `Retry-After`. Change them with `LIMIT_READ_PER_DAY`, `LIMIT_ASK_PER_DAY`, `LIMIT_ASK_GLOBAL_PER_DAY` in `deploy/.env`. Counters live in memory, so a container restart resets them. A client that spoofs `X-Forwarded-For` dodges the per-client cap but not the global one.
- Decide about the Ask log. `rag.log_ask` appends visitor questions to `/data/ask_log.jsonl` inside the `qazcite-api` container, and the file is lost when the container is recreated. The project rules allow only public article metadata, so keep the log off, or delete it after the demo.
- Nightly backup. **[vps]** Run `mkdir -p ~/backups`, then `crontab -e` and add:
  ```
  0 3 * * * cd /var/www/indexing-system && docker compose -f deploy/docker-compose.prod.yml exec -T db pg_dump -U registry -Fc registry > ~/backups/registry-$(date +\%F).dump && find ~/backups -name 'registry-*.dump' -mtime +7 -delete
  ```

## Update a running deploy

CD does this after a merge that you approve. See [CD.md](CD.md). Use the steps below only when CD is off.

**[vps]** Save the current tag for rollback, then pull and rebuild.
```bash
cd /var/www/indexing-system
docker image ls indexing-api --format "{{.Tag}}" | head -1 > .prev_sha
git pull --ff-only
GIT_SHA=$(git rev-parse --short HEAD) docker compose -f deploy/docker-compose.prod.yml up -d --build --remove-orphans
```
Then run `bash deploy/smoke.sh https://qazcite.nurzhqn.com` from your laptop. A schema change runs `docker compose -f deploy/docker-compose.prod.yml exec qazcite-api python -m app.migrate`. Take a `pg_dump` first.

## Rollback

Backend. Start the previous image without a rebuild.
```bash
cd /var/www/indexing-system
GIT_SHA=$(cat .prev_sha) docker compose -f deploy/docker-compose.prod.yml up -d --no-build qazcite-api
```
`docker image ls indexing-api` lists every tag. A rollback does not undo a database restore or a migration, so take a dump before either one. Do not check out a commit from before DIP-43 on the VPS. Its compose file names the service `api` again, which clashes with habit-tracker.

nginx. Put the backup back and reload: `cp /var/www/habit-tracker/nginx/nginx.conf.bak-<date> /var/www/habit-tracker/nginx/nginx.conf`, then `docker exec habit-tracker-nginx-1 nginx -t && docker exec habit-tracker-nginx-1 nginx -s reload`.

Frontend. In the Vercel dashboard, open Deployments, pick the previous production deployment, and choose **Promote to Production** (or `vercel rollback <previous-url>`). To undo, promote the newer one. A rollback does not change env vars or `vercel.json` in git.

## Troubleshooting

| Symptom | Check |
|---|---|
| `network habit-tracker_default declared as external, but could not be found` | the habit-tracker stack is down. Start it, then rerun Part 2 |
| `qazcite-api` restarts in a loop | `logs qazcite-api`. A missing `GEMINI_API_KEY` or `POSTGRES_PASSWORD` stops compose before it starts |
| `nginx -t` fails | restore the backup, don't reload, and send me the error text |
| Browser shows 502 for `qazcite.nurzhqn.com` | rerun the `wget` check in Part 3 step 2. The `qazcite-api` container is down or off the network |
| Certificate warning in the browser | the `qazcite_*.pem` files are missing or stale in `nginx/certs`. Repeat Part 3 step 3 and reload |
| `/health` shows `"articles":0` | the data was not loaded. Run Part 3 step 1 |
| Frontend loads but search fails | the push with `frontend/vercel.json` is not deployed, or the backend smoke fails |
