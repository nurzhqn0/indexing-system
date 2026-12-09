# Prior-work snapshot: QazCite

This file records the state of the project before the CLO1/CLO3 iteration began. It describes a starting point, not a finished product. Work after this point is measured against it.

## Baseline reference

| Item | Value |
|---|---|
| Snapshot date | 2026-12-09 |
| Repository | https://github.com/nurzhqn0/indexing-system (public, branch `main`) |
| Baseline tag | `clo-baseline`, an annotated tag created 2026-12-09 with the message "CLO1/CLO3 prior-work baseline: state before charter iteration (2026-12-09)" |
| Tag object | `d9cf74861de6ee0ef778c352a19d7e11b832b903` |
| Baseline commit | `b403c8949304724913f603533e54067b8240c16c`, "DIP-43: Rename Compose service api to qazcite-api (#4)", 2026-12-03 |
| Earlier tag | `pre-defense-1` points to commit `d079549`, the pre-defense package of 24 Oct 2026 |
| Tag protection | Repository ruleset `freeze-predefense-tags` (id 25717959), enforcement active. It blocks deletion, update and non-fast-forward on `pre-defense-1`, `pre-defense-2`, `final-pre-defense` and `clo-baseline`. Its bypass list is empty |

**Why a snapshot.** The project had three months of work before this iteration. Without a frozen reference, a reviewer cannot tell which work the iteration produced and which it inherited. The tag ruleset means nobody, the repository owner included, can move the tag to a later commit.

## How a reviewer verifies the baseline

Run these from any clone:

```bash
git fetch --tags origin
git rev-parse 'clo-baseline^{commit}'        # b403c8949304724913f603533e54067b8240c16c
git cat-file -t clo-baseline                 # tag (annotated)
git ls-remote --tags origin clo-baseline     # tag object d9cf748..., peeled ^{} b403c89...
git checkout clo-baseline                    # the exact tree before the iteration
git log --oneline clo-baseline | wc -l       # 20
gh api repos/nurzhqn0/indexing-system/rulesets/25717959 \
  --jq '{include: .conditions.ref_name.include, rules: [.rules[].type], bypass: .bypass_actors}'
git log --oneline clo-baseline..origin/main  # everything the iteration added
```

## Inventory of existing assets

| Asset | Path | State at baseline |
|---|---|---|
| Analysis and design report, 11 sections and appendices A to E | `docs/REPORT.md`, `docs/REPORT.pdf` | Done for pre-defense 1 (24 Oct 2026). Not updated since. Its scope predates the 2026-11-11 change |
| Stage specs and status index | `docs/stages/README.md`, `docs/stages/*.md` | S1 to S6, F0 to F4, U0 to U6, P5a and P5c done. U7 unverified. D1 code merged, live state unverified |
| Backend: registry, article search, query language, authors, Ask AI, rate limits | `backend/app/`, `backend/sql/001` to `004`, `backend/tests/` (18 test modules) | Done (stage specs S1 to S5, DIP-40) |
| Vue 3 client | `frontend/`, `frontend/README.md`, design rules in `docs/design/MASTER.md` | Done (F0 to F4, U0 to U6). U7 QA pass not verified |
| OAI-PMH enrichment prototype | `integration/enrichment/` | Done for one journal of the IT/CS subset (DIP-36, Abilkhaiyr) |
| Evaluation harness and results | `eval/`, `eval/HYPOTHESES_articles.md`, `eval/results/*.json` | Done. All verdicts are provisional, see below |
| Deploy runbook and files | `deploy/README.md`, `deploy/docker-compose.prod.yml`, `deploy/nginx-qazcite.conf`, `deploy/smoke.sh`, `frontend/vercel.json` | Code merged (DIP-38, DIP-39). Live state unverified |
| Diagrams and mockups | `diagrams/*.mmd`, `diagrams/exports/`, `diagrams/mockups/` | Done for pre-defense 1. They show the October registry-only design |
| Bibliography | `docs/lit/references.bib` | Done. Guarded by `scripts/check_paths.sh` |
| Pull request template | `.github/pull_request_template.md` | Exists, with headings Goal, Assumptions, Follow-ups and Check output. It has no QA checklist |
| Local gate | `scripts/check.sh`, `scripts/check_paths.sh` | Done (DIP-42). Runs only on a developer machine |
| Working rules | `CLAUDE.md` | Current. It is the most up-to-date description of scope and workflow |
| Project README | `README.md` | Stale. Status dated 23 Oct 2026 says backend and search are "not started" |

**Live deploy check on the snapshot date.** On 2026-12-09, a read-only `curl https://qazcite.nurzhqn.com/health` returned HTTP 200 with `{"status":"ok","journals":243,"articles":444,"author_variants":1121}`. The full `deploy/smoke.sh` run, the Vercel frontend, and D1 stage 5 were not checked, so D1 stays unverified (DIP-50).

## Governance state at baseline

| Check | Command | Result |
|---|---|---|
| Branch protection on `main` | `gh api repos/nurzhqn0/indexing-system/branches/main/protection` | HTTP 404, "Branch not protected". The only ruleset targets tags |
| Reviews on merged pull requests | `gh pr list --state merged --json number,reviews` | Pull requests #1 to #4 merged with 0 reviews |
| Commits on `main` without a pull request since `pre-defense-1` | `git log --first-parent --format=%s pre-defense-1..clo-baseline \| grep -vE '\(#[0-9]+\)$'` | 5 commits on 2026-11-29: DIP-37, DIP-38, DIP-39 (twice), DIP-40. Before 2026-11-29 the written rule was to commit straight to `main` (`docs/REPORT.md` §10.7) |
| Commit subjects with a `DIP-<n>:` key | `git log --format=%s clo-baseline \| grep -c '^DIP-[0-9]*:'` | 18 of 20. The other two are the GitHub web edit and the merge commit of pull request #1 |
| Commit keys match YouTrack tickets | Compare `git log` with `docs/REPORT.md` Appendix D | No for DIP-37 and DIP-38. Appendix D defines DIP-37 as the HS1 pilot and DIP-38 as the embedding latency measurement. In git, DIP-37 is the article search backend and DIP-38 is the deploy setup. `CLAUDE.md` workflow step 1 took the next key from `git log`, not from YouTrack, so YouTrack stopped at DIP-35 while git used DIP-36 to DIP-43. Repaired on 2026-12-09 without rewriting history: DIP-36 to DIP-43 were backfilled in YouTrack from the commits, marked Done, and each names its commit hashes |
| CI | `ls .github` | No workflows. `CLAUDE.md` workflow step 9 says the local gate is the only check |

## Contribution at baseline

Counted with `git shortlog -sn clo-baseline` (20 commits, one of them a merge commit).

| Member | Commits in git | Content in git | Work outside git, per team |
|---|---|---|---|
| Nurzhan Izimbetov (`nurzhqn0`) | 17 | Repository scaffold (DIP-2), report, diagrams, mockups and bibliography (DIP-1), backend, evaluation, frontend code and stage specs (DIP-37), deploy (DIP-38, DIP-39), rate limits (DIP-40), workflow and gate (DIP-41 to DIP-43) | none recorded |
| Abilkhaiyr Sarsenbay (`KinKazuo`) | 3 | OJS OAI-PMH enrichment module (DIP-36), `integration/enrichment/` | Frontend design, data preparation, the user survey, documentation, end-to-end testing |

`git shortlog` lists Nurzhan under two e-mail identities, 11 and 6 commits. `docs/REPORT.md` §10.8 explains the placeholder e-mail on his early commits. The frontend code first landed in Nurzhan's DIP-37 commit, and `CLAUDE.md` states that the frontend belongs to Abilkhaiyr. Git therefore under-counts Abilkhaiyr's share. From this iteration on, each member commits from their own account, and the four-and-four ticket split in [RACI.md](RACI.md) makes both shares visible.

## User survey

The anonymous Google Forms survey ran from 24 Oct to 6 Nov 2026, with a target of at least 30 responses (`docs/REPORT.md` §2.4). Per the team, Abilkhaiyr ran it outside git. It received 0 responses. The results table in `docs/REPORT.md` §2.4 still reads "in progress", and the follow-up discussions U1 to U5 have no notes in the repository. The user need is therefore not validated by users yet; it rests on the Committee list itself and the supervisor's justification (Charter risk on unvalidated need).

## Evaluation results at baseline

These are LLM-judge drafts. Two LLM judges, gemini-pro-latest and gemma-4-31b-it, replaced the planned human raters on 2026-11-14 (`eval/HYPOTHESES_articles.md`, change log; `eval/judging/llm_judges_meta.json`). Disagreements were adjudicated into `eval/judging/adjudicated.csv` and `eval/judging/authors_adjudicated.csv`. Every result file marks the verdicts `provisional`, because the queries are `ai_draft` until the team reviews them. The article and RAG result files record git commit `d079549` with a dirty working tree. The code that produced them is the DIP-37 code before it was committed.

| ID | Hypothesis | Criterion | Result | Verdict | Source |
|---|---|---|---|---|---|
| HA1 | Hybrid fusion beats the best single method | nDCG@10 gain of at least +0.03, adjusted p < 0.05 | H 0.6105 against M3g 0.7841 on 120 queries, difference −0.174 | Not supported | `eval/results/2026-11-15_0225_articles_eval.json` |
| HA2 | Gemini embeddings beat e5-small on cross-lingual queries | M3g − M3e > 0, adjusted p < 0.05 | +0.381 on 25 queries, adjusted p 0.0002 | Supported | same file |
| HA3 | Cyrillic and Latin author unification is accurate and helps author search | F1 ≥ 0.90 and above baseline, Recall@10 above raw ILIKE | Weighted F1 0.9169 against 0.3075. Recall@10 1.0 against 0.4833 on 20 queries | Supported | same file, `eval/results/2026-11-15_authors_test_eval.json` |
| HA4 | RAG answers are grounded | Citation precision ≥ 0.80, invalid citations ≤ 0.05, median faithfulness ≥ 4 | 0.7235, 0.0, 5.0 | Not supported | `eval/results/2026-11-14_1806_rag_eval.json` |

## Initial risks at kickoff

Each risk was observed in the baseline. The charter risk it maps to is in brackets.

- Unreviewed code reached `main`, and nothing technical stops it happening again (R5, fixed by DIP-46).
- The gate runs only on a developer machine, so a pull request can merge with a red or skipped suite (R2, fixed by DIP-47).
- The live deploy has not been checked end to end since 2026-12-03. The manual DNS certificate needs renewal about 60 days after issue (`deploy/README.md`, Part 3), and the issue date is not recorded (R3, DIP-50).
- U7 is unverified, so accessibility or dark-mode defects may show during the demo (R4, DIP-49).
- `README.md`, `docs/REPORT.md` and the diagrams describe the October registry-only scope. A reviewer who reads them first sees a different product (DIP-48 for `README.md`; `docs/REPORT.md` is a paper path).
- All four hypothesis verdicts rest on LLM-drafted labels (R6).
- With two members and one required approval, one absence stops all merges (R1).
- Commit keys DIP-36 to DIP-43 were numbered from `git log` and had no YouTrack ticket. They were backfilled on 2026-12-09 (see the governance table). From this iteration on, YouTrack assigns the key first (DIP-45 updates `CLAUDE.md`).
