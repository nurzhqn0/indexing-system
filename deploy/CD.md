# Backend CD

This page sets up continuous deployment of the backend. After Parts 1 to 4, a merge to `main` deploys to the VPS when the `gate` workflow is green and you approve the run. The frontend is not covered here. See Part 4 of `deploy/README.md`.

```
merge to main -> gate (green) -> backend changed? -> deploy waits for your approval -> SSH to the VPS -> deploy/cd.sh
```

The workflow is `.github/workflows/deploy.yml`. It asks for approval only if the backend changed since the last successful deploy. `deploy/backend_changed.sh` defines which files count. A revert counts as a change too. Vercel deploys the frontend on its own, without an approval. [`deploy/cd.sh`](cd.sh) runs on the VPS and does these steps:

1. It accepts only a full commit SHA that is on `main`. It refuses if the VPS is already at a newer commit, or if `backend/` or `deploy/` has local edits.
2. If the backend did not change since the last good deploy, it makes sure that version is running, runs the smoke test and stops.
3. It builds the new image while the old container keeps serving.
4. It dumps the database to `~/backups`, then applies new migrations.
5. It starts the new container and runs `deploy/smoke.sh`.
6. If the start or the smoke test fails, it starts the last good version again, with that version's image and Compose file. The run turns red.

The last version that passed the smoke test is recorded in `.git/cd-good`. If the SSH connection drops or you cancel the run, the deploy still finishes on the server. Its output is in `.git/cd.log`.

Commands marked **[laptop]** run on your Mac from the repo root. Commands marked **[vps]** run over SSH on the server. Replace `<vps-ip>` with the address that you use for SSH today. Do the parts in order.

## Part 1. Check the VPS

**[vps]**
```bash
cd /var/www/indexing-system
git status --short --branch
id -nG | grep -w docker
docker ps --filter name=qazcite-api --format '{{.Image}} {{.Status}}'
docker compose -f deploy/docker-compose.prod.yml exec -T db \
  psql -U registry -d registry -tAc 'SELECT filename FROM schema_migrations ORDER BY 1'
df -h /var/lib/docker
command -v flock
bash deploy/smoke.sh https://qazcite.nurzhqn.com
```

| Check | Expected | If not |
|---|---|---|
| `git status` | `## main...origin/main`, and no lines that start with ` M` | Undo or commit the local edits. The script only fast-forwards `main` |
| `id` | a line that contains `docker` | `sudo usermod -aG docker $USER`, then log in again |
| `docker ps` | `indexing-api:<short sha> Up ...` | Run Part 2 of `deploy/README.md` first |
| `schema_migrations` | `001_schema.sql` to `004_decouple_registry.sql`, four rows | Stop. The first deploy would run the missing files against live data. Find out why they are missing |
| `df` | more than 5 GB available | Free some space. The script refuses to build below 5 GB, because a full disk also breaks your other apps |
| `flock` | a path | `sudo apt install util-linux` |
| smoke | three PASS lines | Fix the server first. The script uses this same test to decide on a rollback |

## Part 2. Create a key that can only deploy

1. **[laptop]** Create the key without a passphrase, because GitHub Actions can't type one.
   ```bash
   ssh-keygen -t ed25519 -N '' -C github-actions-cd -f ~/.ssh/qazcite_cd
   cat ~/.ssh/qazcite_cd.pub
   ```

2. **[vps]** Log in as the user that owns `/var/www/indexing-system`. Open `~/.ssh/authorized_keys` with `nano` and add one new line. Keep your existing lines.
   ```
   command="bash /var/www/indexing-system/deploy/cd.sh",restrict ssh-ed25519 AAAA...rest-of-the-public-key... github-actions-cd
   ```
   `command=` makes the server run `cd.sh` whatever the client asks for. `restrict` turns off the terminal and port forwarding. A stolen key can only redeploy a commit that is already on `main`.

3. **[laptop]** Test the restriction. The script is not on the VPS yet, so this must fail with `No such file or directory` and must not print a username.
   ```bash
   ssh -i ~/.ssh/qazcite_cd -o IdentitiesOnly=yes myrzanizimbetov@<vps-ip> whoami
   ```
   If it prints a username, the `command=` part is missing. If it says `Permission denied (publickey)`, the line is wrong or the server ignores `authorized_keys`. Google Cloud VMs with OS Login turned on can do that.

GitHub runners have no fixed IP address, so the SSH port must accept connections from any address. If your firewall allows only your own IP, the deploy run times out.

## Part 3. Create the GitHub environment and secrets

The secrets live in an environment named `production`. Only a job from `main` that you approved can read them. KinKazuo has write access to the repo, so without the approval their merges would deploy too.

1. **[laptop]** Create the environment with you as the reviewer, and allow only `main`.
   ```bash
   gh api -X PUT repos/nurzhqn0/indexing-system/environments/production --input - <<JSON
   {"reviewers":[{"type":"User","id":$(gh api user --jq .id)}],
    "deployment_branch_policy":{"protected_branches":false,"custom_branch_policies":true}}
   JSON
   gh api -X POST repos/nurzhqn0/indexing-system/environments/production/deployment-branch-policies -f name=main
   ```
   Check it in **Settings > Environments > production**. You must see your name under **Required reviewers** and `main` under **Deployment branches and tags**. Leave **Prevent self-review** off, or you can't approve your own merges.

2. **[laptop]** Print the host key that your Mac already trusts for the VPS.
   ```bash
   ssh-keygen -F <vps-ip>
   ```
   It must print at least one key line. If it prints nothing, you connect with a different name. Use that name here and in `DEPLOY_TARGET`.

3. **[laptop]** Store the three secrets.
   ```bash
   gh secret set DEPLOY_SSH_KEY --env production < ~/.ssh/qazcite_cd
   ssh-keygen -F <vps-ip> | gh secret set DEPLOY_KNOWN_HOSTS --env production
   gh secret set DEPLOY_TARGET --env production --body 'myrzanizimbetov@<vps-ip>'
   gh secret list --env production
   ```
   The list must show all three names. `POSTGRES_PASSWORD` and `GEMINI_API_KEY` stay in `deploy/.env` on the VPS. Don't add them to GitHub.

## Part 4. First deploy

1. Finish Parts 1 to 3, then merge the PR that adds `deploy.yml`. If the `production` environment does not exist at that point, GitHub creates one without the approval rule. When `gate` is green on `main`, a `deploy` run appears in the **Actions** tab with the status **Waiting**. Don't approve it yet.

2. **[vps]** Get the script and run it once by hand, so that you watch the first deploy yourself.
   ```bash
   cd /var/www/indexing-system
   git pull --ff-only
   bash deploy/cd.sh "$(git rev-parse HEAD)"
   ```
   It must end with `deploy: <sha> is live`, or with `backend unchanged` and three PASS lines. The migration step must print `applied: nothing new`, unless you merged a new file in `backend/sql/`.

3. **[laptop]** Repeat the restriction test from Part 2. Now it must print `deploy: expected one full commit SHA`.
   ```bash
   ssh -i ~/.ssh/qazcite_cd -o IdentitiesOnly=yes myrzanizimbetov@<vps-ip> whoami
   ```

4. In the **Actions** tab, open the waiting run, choose **Review deployments**, select `production`, and approve. The run must turn green with `backend unchanged` and three PASS lines in its log.

5. Open `https://habitflow.devhouse.kz` and `https://muallim.nurzhqn.com` once to confirm that they still load.

6. **[laptop]** Delete the private key from your Mac. GitHub has its copy, and you can make a new key at any time.
   ```bash
   rm ~/.ssh/qazcite_cd ~/.ssh/qazcite_cd.pub
   ```

## Daily use

- **Deploy.** Merge, wait for the green gate, then approve the run. A run that you never approve does nothing, and the next run includes its changes. If the backend did not change, the run turns green without a deploy.
- **A change to both parts.** The frontend can go live before you approve the backend. If the frontend needs a new API, merge and deploy the backend PR first.
- **A change to `cd.sh` or `smoke.sh`.** It reaches the VPS with the next backend deploy. A new `cd.sh` takes effect in the deploy after that one.
- **Several merges in a row.** Approve only the newest run and reject the older ones. After the newest one is deployed, the script refuses the older ones.
- **Retry.** Open the failed run and choose **Re-run jobs**. A second run of the same commit is safe.
- **A new value in `deploy/.env`.** The next backend deploy applies it. To apply it now, run this **[vps]**: `GIT_SHA=<tag that docker ps shows> docker compose -f deploy/docker-compose.prod.yml up -d --no-build`.
- **Schema changes.** The rollback restores the code, not the database. Write migrations that the previous version can still run with, such as a new nullable column. Drop old columns in a later PR.
- **Rate limits.** Each backend deploy restarts the API, so the daily counters start again from zero.

## Roll back by hand

Use this when the smoke test passed but the new version is wrong. **[vps]**
```bash
cd /var/www/indexing-system
GIT_SHA=$(cat .prev_sha) docker compose -f deploy/docker-compose.prod.yml up -d --no-build qazcite-api
bash deploy/smoke.sh https://qazcite.nurzhqn.com
```
Then revert the bad commit on `main` before you approve another deploy. The next approved run deploys the newest `main`, so it brings the bad version back if the commit is still there.

To restore data after a bad migration, pick the dump from before that deploy. This command replaces the live data.
```bash
ls -lt ~/backups/pre-deploy-*.dump
docker compose -f deploy/docker-compose.prod.yml exec -T db \
  pg_restore -U registry -d registry --clean --if-exists --no-owner < ~/backups/<file>.dump
```

## Turn CD off

**[vps]** Delete the `github-actions-cd` line from `~/.ssh/authorized_keys`. Every later run fails at login and the server stays as it is. To stop the runs too, choose **Actions > deploy > Disable workflow** in GitHub.

## Troubleshooting

| Message in the run | Cause and fix |
|---|---|
| `Host key verification failed` | `DEPLOY_KNOWN_HOSTS` has no key for the address in `DEPLOY_TARGET`. Repeat Part 3 steps 2 and 3 |
| `Permission denied (publickey)` | The line in `authorized_keys` does not match the key. Repeat Part 2 |
| `Connection timed out` | The firewall blocks GitHub. Open the SSH port |
| `Not possible to fast-forward` or `would be overwritten by merge` | Someone changed files on the VPS. Run `git status` there |
| `only N GB free, not building` | `docker system df` shows what uses the disk. Check with your other apps before you prune anything |
| `already at a newer commit` | You approved an older run. Approve the newest one |
| `has local edits on the VPS` | Run `git status` in `/var/www/indexing-system` and undo the edits |
| `was rolled back` | The old version is live. Read the logs on the VPS with `docker compose -f deploy/docker-compose.prod.yml logs --tail 100 qazcite-api`. After a rollback this shows the old container, so to see the error run `bash deploy/cd.sh <sha>` on the VPS and read the logs from a second terminal |
| The run never appears | The `gate` run on `main` was cancelled or failed. A newer push cancels the older gate, and the newer run deploys both |
