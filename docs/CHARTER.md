# Project charter: QazCite

| Item | Value |
|---|---|
| Project | Diploma project "Intelligent System for Indexing Academic Journals (КОКСНВО МНВО РК)", working name QazCite |
| Repository | https://github.com/nurzhqn0/indexing-system (public, branch `main`) |
| Task board | YouTrack project `DIP`, https://indexing-system.youtrack.cloud/projects/DIP |
| Team | Nurzhan Izimbetov (`nurzhqn0`), Abilkhaiyr Sarsenbay (`KinKazuo`), group SE-2421 |
| Supervisor | Symbat Nurgaliyeva, PhD |
| Competition track | Track B, Engineering Governance and Zero-Defect |
| Iteration | starts 2026-12-09 at tag `clo-baseline` (commit `b403c89`), ends 2026-12-09 |
| Companion documents | [MVP.md](MVP.md), [PRIOR_WORK.md](PRIOR_WORK.md), [RACI.md](RACI.md) |

Paths in this package are relative to the repository root.

## Problem statement

**Product problem.** Researchers, teachers and PhD students in Kazakhstan must check whether a journal is on the Committee's list of recommended journals, and at which level, before they submit a paper. The Committee publishes the list as a spreadsheet: 243 rows in the edition of 15 Sep 2026, with titles in Kazakh, Russian and English mixed in one cell (`docs/REPORT.md` §1, §2.6). The same users need to find earlier papers in Kazakh journals. That metadata sits on separate OJS journal sites, partly in Cyrillic, and the same author appears under Cyrillic and Latin spellings (`docs/stages/S2.md`). The survey ran from 24 Oct to 6 Nov 2026 and received 0 responses, so the need is an assumption grounded in the Committee list and the supervisor's justification, not yet validated by users (risk R7).

**Iteration problem.** The product works, but its delivery process cannot be audited. At the baseline, `main` has no branch protection, the four merged pull requests have zero reviews, five commits went to `main` without a pull request, there is no CI, and `README.md` still describes the October plan (see [PRIOR_WORK.md](PRIOR_WORK.md)). This iteration fixes the process and verifies the two unfinished stages. It adds no product features.

## Stakeholders

| Stakeholder | Role and interest | Influence | Engagement |
|---|---|---|---|
| Course instructor (CLO1/CLO3 assessor) | Grades the charter, the MVP, repository and board traceability, and the defense | High | Submission bundle (DIP-51), live demo and Q&A, read access to the public repository and the board |
| Supervisor, Symbat Nurgaliyeva, PhD | Diploma scope, evaluation integrity, milestones (`docs/REPORT.md` §10.2) | High | Weekly meeting. Consulted before any scope change. Informed of merged work through the repository |
| Nurzhan Izimbetov (`nurzhqn0`) | Backend and search core, repository governance, deploy | High | Owns 4 tickets, reviews every pull request by Abilkhaiyr |
| Abilkhaiyr Sarsenbay (`KinKazuo`) | Frontend and data integration, survey, documentation, end-to-end QA | High | Owns 4 tickets, reviews every pull request by Nurzhan |
| Researchers, teachers, PhD students | Find a journal's list level and find papers in Kazakh journals | Medium | Survey (`docs/REPORT.md` §2.4), demo walkthrough |
| Librarians, dissertation-council staff | Verify a journal's status for a defense | Low | Survey target group |
| Journal operators (Scientific Journal of Astana IT University, ENU Bulletin Math/CS/Mechanics) | Their OAI-PMH endpoints are harvested | Low | Polite harvesting only: at least 3 s between requests, public metadata only, no admin e-mails stored (`CLAUDE.md`, Rules) |
| Committee (КОКСНВО МНВО РК) | Publishes the official list | Low | Not engaged. QazCite shows the source edition and makes no official decisions |

## Objectives

**Academic objectives (CLO1, CLO3)**
- AO1. Merge the charter, MVP, prior-work snapshot and RACI into `docs/` through reviewed pull requests (DIP-44, DIP-45).
- AO2. Trace every change after `clo-baseline` from a YouTrack `DIP` ticket to a branch, to a reviewed pull request, to one squash commit on `main`.
- AO3. Give each member four tickets as owner and every pull request of the other member as reviewer.

**Product objectives**
- PO1. Keep the shipped product reachable for the demo: registry search, article search, author pages and Ask AI (DIP-50).
- PO2. Close the two unverified stages, `docs/stages/U7.md` and `docs/stages/D1.md`, with recorded evidence (DIP-49, DIP-50).
- PO3. Make `README.md` describe the product as built at the end of the iteration (DIP-48).

## Scope

**In scope**
- The product as built at `clo-baseline`. It has registry search over 243 journals, an article index of two OJS journals harvested over OAI-PMH, a Scopus-style query language, hybrid search, author pages, Ask AI with citations, and a trilingual Vue client. [MVP.md](MVP.md) lists each item with its evidence.
- The this-iteration Must-Haves in [MVP.md](MVP.md): charter package, board, README refresh, U7 verification, D1 live deploy verification, CI gate, and the `main` ruleset.

**Out of scope**
- New product features, including the Won't-Have list in [MVP.md](MVP.md).
- Any change to `eval/HYPOTHESES_articles.md`, queries, labels or `eval/results/*.json`. Reported numbers stay as they are.
- `docs/REPORT.md` and the paper paths guarded by `scripts/check_paths.sh`.
- VPS work beyond the steps in `deploy/README.md`, and any change to the other applications on that VPS.

## Success criteria

SC2, SC3, SC4, SC7 and SC8 are checked by a command that anyone can rerun. SC5 is checked on the board. SC1 needs the instructor's decision, and SC6 adds one manual browser check to its smoke command.

| ID | Criterion | Verification method | Evidence |
|---|---|---|---|
| SC1 | Charter package accepted | DIP-44 and DIP-45 pull requests merged with one approval each, and the instructor accepts the package without open scope issues | `gh pr view <n> --json reviews,mergedAt`, instructor feedback |
| SC2 | Zero direct pushes to `main` after the baseline | Every first-parent commit after `clo-baseline` ends in `(#<PR>)`. The `main` ruleset requires a pull request and has an empty bypass list | `git log --first-parent --format=%s clo-baseline..origin/main \| grep -cvE '^DIP-[0-9]+: .+ \(#[0-9]+\)$'` prints `0`. `gh api repos/nurzhqn0/indexing-system/rulesets` |
| SC3 | Every merged pull request is approved by the other member | No pull request merged on or after 2026-12-09 lacks an approval from someone other than its author | The audit command in [RACI.md](RACI.md), "Audit commands", prints nothing |
| SC4 | Every merged pull request passed the CI gate | The `gate` job ran `bash scripts/check.sh` and passed on the final commit of each pull request | `gh pr checks <n>`, `gh run list --workflow gate.yml` |
| SC5 | 100% of Must-Have tickets done | DIP-44 to DIP-51 are in the board's Done column, and each links to a merged pull request or recorded evidence | YouTrack board, DIP-44 to DIP-51 |
| SC6 | Live deploy verified | `deploy/smoke.sh` exits 0 against the backend and the Vercel production URL, and one Articles search and one Ask question work in a browser | Smoke output and screenshots attached to DIP-50 |
| SC7 | U7 closed | Acceptance criteria 1 to 5 of `docs/stages/U7.md` pass, and the U7 row in `docs/stages/README.md` reads `done` | Sweep summary counts and `check.sh` output attached to DIP-49 |
| SC8 | Balanced accountability | Each member authors at least 3 merged pull requests and approves at least 3 of the other member's pull requests in the iteration | `gh pr list --state merged --search "merged:>=2026-12-09" --json author,reviews` |

## Scope change record

| Field | Value |
|---|---|
| Date | 2026-11-11 |
| Change | Scope widened from registry-only search to registry search plus article search |
| Before | Search over the 243-journal registry only. Hypotheses HS1 to HS3. `docs/REPORT.md` §1 lists "full article-level indexing, citation analysis" as out of scope |
| After | The registry stays and is searched by name (`backend/app/search.py`). A new article index holds the metadata of every paper from two OJS journals, harvested over OAI-PMH: 314 active AITU records and 128 active ENU records (`eval/results/2026-11-11_import_articles.json`). New features are a Scopus-style query language, Cyrillic and Latin author unification, hybrid FTS + e5-small + Gemini Embedding 2 search fused by RRF, and Ask AI answers with citations (`CLAUDE.md`, top section; `docs/stages/S1.md` to `S6.md`) |
| Reason | The October pilot on the registry did not support HS1. Hybrid H1 scored MRR@10 0.665 against 0.769 for vector search alone (`eval/results/2026-10-25_pilot_e5-small.json`). Risk R2 in `docs/REPORT.md` §10.5 had predicted that a 243-row registry is too small to separate the methods. The final paper needed a measurable research question |
| Controls | Hypotheses HA1 to HA4 were fixed in `eval/HYPOTHESES_articles.md` on 2026-11-11, before any article-level run. Later changes are dated entries in its change log |
| Supervisor sign-off | Verbal approval by the supervisor; no written record. Listed as a risk |
| Documents not yet updated | `README.md` (DIP-48 fixes it). `docs/REPORT.md` still shows the October scope and is a paper path, so it changes only on the team's explicit decision |

## Assumptions

- Both members keep write access to the repository and the YouTrack project for the whole iteration.
- The VPS and the Vercel project from `docs/stages/D1.md` stay available. The Gemini API key keeps working for Ask AI.
- GitHub Actions minutes on the public repository cover one gate run per pull request.
- The instructor accepts the YouTrack `DIP` project as the task board.

## Constraints

- Two people. A rule that needs one approval means the other member reviews every pull request.
- `CLAUDE.md` binds every change: one DIP per pull request, squash merge, parameterized SQL only, no secrets or paper files in git (`scripts/check_paths.sh`).
- Evaluation integrity rules forbid tuning on eval queries and require that reported numbers come only from `eval/results/*.json`.
- Only Nurzhan runs VPS steps, by hand (`CLAUDE.md`, Deploy).
- `/api/ask` spends Gemini quota. Daily caps live in `backend/app/ratelimit.py`.

## Risks

| ID | Risk | Likelihood | Impact | Mitigation | Owner |
|---|---|---|---|---|---|
| R1 | One member is absent, and the approval rule blocks all merges | Medium | Medium | Work continues on branches. Merges wait up to 24 h. See [RACI.md](RACI.md), "Continuity" | Both |
| R2 | The CI job cannot reproduce the local gate (no imported data for the DB suite, Python venv path, `main` missing in a shallow checkout) | Medium | High | DIP-47 acceptance criteria name each requirement. The ruleset (DIP-46) is enabled only after a green run | Nurzhan |
| R3 | The live deploy has drifted since 2026-12-03 (certificate expiry, container down) | Medium | High | DIP-50 runs the `deploy/README.md` smoke steps early in the iteration, before the demo | Nurzhan |
| R4 | U7 sweeps find more defects than fit in the iteration | Medium | Medium | U7 allows listing a remaining issue with a reason. Fixes beyond the budget become new tickets | Abilkhaiyr |
| R5 | Scope creep: features enter through "small" pull requests | Low | High | Every pull request needs a `DIP` ticket from the MVP. New ideas go to Should-Have or Won't-Have | Nurzhan |
| R6 | Defense questions on HA1 to HA4 expose that labels are LLM drafts | Medium | Medium | [PRIOR_WORK.md](PRIOR_WORK.md) labels every number as provisional and links its result file | Both |
| R7 | The user need is not validated: the survey got 0 responses and the 2026-11-11 pivot has only verbal supervisor approval | High | Medium | Charter states the need as an assumption. Won't-Have list blocks new features built on it. Usability walkthroughs with real users are a v2 entry condition | Abilkhaiyr |

## Track B trade-off

The team chose governance rigor over delivery speed and feature scope. The iteration ships no new feature. Every change waits for the other member's approval and a green CI run, so a one-line fix takes as long as the reviewer's response time plus one gate run. In return, every line on `main` after `clo-baseline` can be traced to a ticket, a review and a passing gate (SC2 to SC4).
