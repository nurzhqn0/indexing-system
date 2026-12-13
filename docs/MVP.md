# Agreed MVP: QazCite, CLO1/CLO3 iteration

The MVP has two parts. Rows MVP-01 to MVP-11 were built before this iteration and are frozen at tag `clo-baseline` (commit `b403c89`). Rows MVP-12 to MVP-19 are this iteration's work. They add governance and verification and no new features. Each status links to the file or command that proves it. Tickets `DIP-44` to `DIP-51` were created in YouTrack on 2026-12-09, each with the acceptance criteria in the table at the end.

Baseline statuses come from `docs/stages/README.md` and the named result files. The gate was not rerun for this snapshot. The first green CI run (DIP-47) re-proves MVP-03, MVP-09 and MVP-10 on a clean machine.

## How the line was drawn

1. A baseline feature stays in v1 only if it has a stage spec marked `done` in `docs/stages/README.md` or a merged commit with tests.
2. A this-iteration item enters the MVP only if a Track B criterion or an open verification gap needs it. At `clo-baseline`, U7 and D1 were both marked `unverified` in `docs/stages/README.md`. DIP-50 has since verified D1.
3. Anything that adds a data source, stores user data, or changes a reported number is v2.

## MoSCoW table

| ID | Feature or deliverable | Priority | Definition of Done | Status and evidence |
|---|---|---|---|---|
| MVP-01 | Registry search over 243 Committee journals, with status check | Must | `/health` reports `"journals":243`. `/api/search?q=astana` returns results | Done at `clo-baseline` (`b403c89`). `backend/app/search.py`, `backend/app/importer.py`, `deploy/smoke.sh` |
| MVP-02 | Article index of two OJS journals, harvested over OAI-PMH, metadata only | Must | Import report shows every record of both journals, with deleted records skipped | Done at `clo-baseline`. 314 active AITU and 128 active ENU records in `eval/results/2026-11-11_import_articles.json`. Spec `docs/stages/S1.md` |
| MVP-03 | Scopus-style advanced query language | Must | Parser and compiler tests pass, including the SQL injection tests | Done at `clo-baseline`. `backend/app/query/`, `backend/tests/test_query_parser.py`, `backend/tests/test_query_injection.py`. Spec `S3.md` |
| MVP-04 | Hybrid article search: FTS, e5-small and Gemini Embedding 2, fused by RRF | Must | All systems scored on 120 queries | Done at `clo-baseline`. `backend/app/article_search.py`, `eval/results/2026-11-15_0225_articles_eval.json`. Spec `S4.md` |
| MVP-05 | Author pages with Cyrillic and Latin name unification | Must | Pairwise F1 measured on the stratified test pairs | Done at `clo-baseline`. `backend/app/authors.py`, `eval/results/2026-11-15_authors_test_eval.json`. Spec `S2.md` |
| MVP-06 | Ask AI: answers with clickable citations | Must | 30 eval questions answered, invalid-citation rate measured | Done at `clo-baseline`. `backend/app/rag.py`, `eval/results/2026-11-14_1806_rag_eval.json`. Specs `S5.md`, `F2.md` |
| MVP-07 | Vue 3 client in Kazakh, Russian and English: home, journals, articles, article, authors, author, Ask | Must | Specs F0 to F4 and U0 to U6 marked `done` in `docs/stages/README.md` | Done at `clo-baseline`. `frontend/README.md`, `docs/stages/README.md` |
| MVP-08 | Evaluation harness with hypotheses HA1 to HA4 fixed before the runs | Must | Results JSON for every hypothesis | Done at `clo-baseline`. `eval/HYPOTHESES_articles.md`, `eval/run_eval_articles.py`. Spec `S6.md` |
| MVP-09 | Daily API rate limits, per client and global | Must | `backend/tests/test_ratelimit.py` passes | Done at `clo-baseline` (DIP-40). `backend/app/ratelimit.py` |
| MVP-10 | Local gate that fails on a skipped suite, plus the paper and secret path guard | Must | `bash scripts/check.sh` exits 0 only when every suite ran | Done at `clo-baseline` (DIP-42). `scripts/check.sh`, `scripts/check_paths.sh` |
| MVP-11 | Deploy code: Compose stack, nginx route, Vercel rewrites, smoke script | Must | Files merged. The live state is MVP-15 | Code done at `clo-baseline` (DIP-38, DIP-39). `deploy/`, `frontend/vercel.json`. Live state unverified at baseline. See MVP-15 for verification |
| MVP-12 | Charter package in `docs/`: CHARTER, MVP, PRIOR_WORK, RACI | Must | Four files merged through two reviewed pull requests | This iteration. DIP-44, DIP-45 |
| MVP-13 | YouTrack board with columns, WIP limits, fields and DIP-44 to DIP-51 | Must | Board matches [RACI.md](RACI.md), "Board and traceability" | This iteration. DIP-45 |
| MVP-14 | `README.md` describes the current product | Must | No statement in `README.md` contradicts `CLAUDE.md` or the code | This iteration. DIP-48 |
| MVP-15 | D1 live deploy verification | Must | `deploy/smoke.sh` passes on the backend and frontend URLs, plus one browser search and one Ask | [Verified in DIP-50](stages/README.md) |
| MVP-16 | U7 accessibility, responsive and dark-mode verification | Must | Acceptance criteria 1 to 5 in `docs/stages/U7.md` pass | This iteration. DIP-49 |
| MVP-17 | CI gate workflow that runs `scripts/check.sh` on every pull request | Must | `gate` job is green on a pull request. Only the DB suite is skipped, by the explicit `CHECK_SKIP_DB=1` flag, and the PR carries a full local run with the DB up | This iteration. DIP-47 |
| MVP-18 | `main` ruleset: pull request, 1 approval, CI gate required, no bypass | Must | `gh api repos/nurzhqn0/indexing-system/rulesets` shows the rules. A direct push to `main` is rejected | This iteration. DIP-46 |
| MVP-19 | Demo run-through and submission bundle | Must | Demo script run end to end on the live URL. Bundle holds the 5 deliverables and the audit output | This iteration. DIP-51 |
| MVP-20 | QA checklist in `.github/pull_request_template.md` | Should | Template lists: gate output, spec Verification run, manual UI check for frontend changes | Not ticketed. Taken only when all Musts are Done |
| MVP-21 | D1 hardening: Gemini daily quota, nightly `pg_dump`, decision on the Ask log | Should | The checks in `docs/stages/D1.md`, stage 5 | Monthly spend cap in place. Nightly backup and Ask log decision moved to DIP-52 |
| MVP-22 | Survey summary written into the docs | Should | Response count 0 and per-question results recorded | Not ticketed |
| MVP-23 | Team review of AI-drafted eval queries and labels | Could | Labels reviewed, eval rerun under the `CLAUDE.md` integrity rules | Next iteration. It changes reported numbers |
| MVP-24 | One product name in the UI | Could | UI title and docs use one name (the UI says "KZ Scholar Search", the deploy says `qazcite`) | Next iteration |
| MVP-25 | More than two harvested journals | Won't (v1) | Not applicable | Deferred, see rationale |
| MVP-26 | User accounts and saved searches | Won't (v1) | Not applicable | Deferred, see rationale |
| MVP-27 | Citation metrics and h-index | Won't (v1) | Not applicable | Deferred, see rationale |
| MVP-28 | Native mobile apps | Won't (v1) | Not applicable | Deferred, see rationale |
| MVP-29 | Tuning RAG until citation precision passes 0.80 | Won't (v1) | Not applicable | Deferred, see rationale |

## Why the Won't-Have items stay out of v1

- **More than two journals (MVP-25).** Each new OJS source needs a polite harvest (at least 3 s between requests), text repair, and new embeddings. The ENU import alone needed 2,960 Latin "i" OCR fixes (`eval/results/2026-11-11_import_articles.json`). A larger corpus also changes the pools behind the reported results. Those results are pinned by hashes in `eval/results/2026-11-15_0225_articles_eval.json`, so the reported numbers would no longer reproduce.
- **User accounts and saved searches (MVP-26).** The data rule in `CLAUDE.md` allows only public article metadata. Accounts mean storing personal data, plus authentication, password reset and a privacy policy. `docs/REPORT.md` §1 already excludes accounts.
- **Citation metrics and h-index (MVP-27).** The index holds titles, abstracts, keywords and authors. It has no reference lists, so citation counts would need full-text PDF parsing. `docs/REPORT.md` §1 excludes citation analysis.
- **Mobile apps (MVP-28).** The web client targets widths down to 375 px (sweep list in `docs/stages/U7.md`). A native app adds a second codebase with its own QA.
- **Tuning RAG past 0.80 (MVP-29).** HA4 is recorded as not supported, with citation precision 0.7235 against the 0.80 threshold (`eval/results/2026-11-14_1806_rag_eval.json`). `CLAUDE.md` forbids choosing RAG parameters by eval scores. Tuning until the threshold passes would turn a pre-registered test into a fitted one.

## Risks of pulling v2 into v1

- **Schedule.** Each Won't item is larger than the whole Must list. Any one of them would push DIP-46 to DIP-51 past the iteration end, and those tickets carry the Track B score.
- **Unverifiable numbers.** More journals or RAG tuning change the corpus or the method after the hypotheses were fixed. HA1 to HA4 could no longer be defended as pre-registered.
- **Privacy and security.** Accounts bring personal data into a public repository project whose rules allow only public metadata.
- **Review load.** Two people review every pull request. A feature-sized pull request gets a shallow review, and that defeats the zero-defect goal.

## Tickets for this iteration

All tickets use Priority P1 and the board fields in [RACI.md](RACI.md). Due dates are set when the tickets are created. The P1 deadline is 2026-12-09.

| Ticket | Title | Assignee | CLO | Depends on | Acceptance criteria |
|---|---|---|---|---|---|
| DIP-44 | Add charter and prior-work snapshot to `docs/` | Nurzhan | CLO1, CLO3 | none | `docs/CHARTER.md` and `docs/PRIOR_WORK.md` merged through one pull request approved by Abilkhaiyr. Every command in PRIOR_WORK "How to verify" runs and gives the stated output |
| DIP-45 | Add MVP and RACI to `docs/`, set up the YouTrack board | Abilkhaiyr | CLO1, CLO3 | none | `docs/MVP.md` and `docs/RACI.md` merged, approved by Nurzhan. Board has the 5 columns, the In Progress limit of 4, and fields Assignee, Priority, CLO tag and Due date. DIP-44 to DIP-51 exist with these acceptance criteria before the DIP-44 pull request opens, so all four docs use real keys. `CLAUDE.md` workflow step 1 says the key comes from the YouTrack ticket |
| DIP-46 | Protect `main` with a ruleset | Nurzhan | CLO3 | DIP-47 | Require a pull request, one approval, a passing `gate` and squash merging. Block direct pushes, force pushes and deletion. Verify the ruleset has no bypass actors and attach the JSON to DIP-46 |
| DIP-47 | Run `scripts/check.sh` in GitHub Actions | Nurzhan | CLO3 | none | The `gate` job in `.github/workflows/gate.yml` runs on pull requests and pushes to `main`. It checks out full history and runs the path guard, backend unit tests, enrichment tests, frontend build and Vitest. Only CI sets `CHECK_SKIP_DB=1` because imported data is unavailable there. Each PR includes the full local run with the database up |
| DIP-48 | Refresh `README.md` to the current state | Abilkhaiyr | CLO1, CLO3 | DIP-47 | `README.md` states the 2026-11-11 scope, the real layout (`eval/`, `deploy/`), the PR workflow in place of "commits go straight to main", the e5-small and Gemini Embedding 2 models, the deploy URL, and links to `docs/CHARTER.md`. Nurzhan approves |
| DIP-49 | Verify U7: accessibility, responsive and dark mode | Abilkhaiyr | CLO3 | none | Acceptance criteria 1 to 5 of `docs/stages/U7.md` pass. The sweep summary counts are attached. The U7 row in `docs/stages/README.md` changes to `done` in the same pull request |
| DIP-50 | Verify D1: live deploy | Nurzhan | CLO1, CLO3 | none | Stage 3 and stage 4 checks of `docs/stages/D1.md` pass: `bash deploy/smoke.sh https://qazcite.nurzhqn.com` and `bash deploy/smoke.sh <vercel-url>` exit 0. Abilkhaiyr confirms one Articles search and one Ask question in a browser. Output and screenshots are attached. The D1 row in `docs/stages/README.md` is updated |
| DIP-51 | Run the demo and assemble the submission bundle | Abilkhaiyr | CLO1, CLO3 | DIP-44 to DIP-50 | Demo script run end to end on the live URL with eval-free inputs (`frontend/src/i18n/noEvalNames.test.js`). Bundle holds the 4 docs, a board screenshot, the ruleset JSON, and the output of the audit commands in [RACI.md](RACI.md). Nurzhan reviews |
