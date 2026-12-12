# Individual responsibilities, board and traceability: QazCite

## Team

| Member | GitHub | Role | Primary areas | Tickets this iteration |
|---|---|---|---|---|
| Nurzhan Izimbetov | `nurzhqn0` | Backend and Search Core Engineer | Backend, search, evaluation, repository governance, CI, VPS deploy | DIP-44, DIP-46, DIP-47, DIP-50 |
| Abilkhaiyr Sarsenbay | `KinKazuo` | Frontend and Data Integration Engineer | Frontend design and code, data preparation, user survey, documentation, end-to-end QA | DIP-45, DIP-48, DIP-49, DIP-51 |
| Symbat Nurgaliyeva, PhD | none | Supervisor | Scope, evaluation integrity, milestones | Consulted or Informed only |

Roles match `docs/REPORT.md` §1 and §10.2 and `README.md`, Team.

## RACI matrix

R is Responsible (does the work). A is Accountable (owns the outcome and signs off), with exactly one A per row. C is Consulted before the work. I is Informed after it.

| Deliverable or duty | Nurzhan | Abilkhaiyr | Supervisor |
|---|---|---|---|
| `docs/CHARTER.md` (DIP-44) | A, R | C | C |
| `docs/PRIOR_WORK.md` (DIP-44) | A, R | C (outside-git inventory, survey) | I |
| `docs/MVP.md` (DIP-45) | C | A, R | C |
| `docs/RACI.md` (DIP-45) | C | A, R | I |
| YouTrack board setup and backlog (DIP-45) | C | A, R | I |
| `main` ruleset (DIP-46) | A, R | C | I |
| CI gate workflow (DIP-47) | A, R | C (frontend suites) | I |
| `README.md` refresh (DIP-48) | C | A, R | I |
| U7 accessibility, responsive and dark-mode verification (DIP-49) | C | A, R | I |
| D1 live deploy verification (DIP-50) | A, R (VPS and backend smoke) | R (browser check of Articles and Ask) | I |
| Live demo and Q&A | A, R (backend, search, Ask AI) | R (UI walkthrough, languages, themes) | I |
| Submission bundle (DIP-51) | C | A, R | I |
| Review and approval of Nurzhan's pull requests | none | A, R | I (significant changes) |
| Review and approval of Abilkhaiyr's pull requests | A, R | none | I (significant changes) |
| Gate output pasted in each own pull request | R | A, R | none |
| Ticket key in branch, pull request title and commit | A, R | R | none |
| Board hygiene: WIP limit, ticket state matches pull request state | R | A, R | none |
| Scope change control | A, R | R | C |
| Paper and secret path guard (`scripts/check_paths.sh`) | A, R | R | none |
| Mid-iteration checkpoint: PRIOR_WORK accuracy, blockers, MVP match | R | A, R | I |

Count of A by member: Nurzhan 10, Abilkhaiyr 10.

## Cross-review rule

Each member reviews and approves every pull request of the other member. Nobody approves their own pull request. GitHub does not count an author's approval, and the `main` ruleset (DIP-46) requires one approval and has no bypass, so the rule is enforced by the repository. The reviewer checks five things before approving:

1. The title is `DIP-<n>: <message>`, and the ticket exists on the board.
2. Every changed path traces to the ticket's goal (`CLAUDE.md`, Scope of a change).
3. The `gate` check is green on the final commit.
4. The pull request body has the gate output and the spec's Verification result.
5. A frontend change was opened in a browser at 1440 px and 375 px, in light and dark themes.

## Continuity

A member who expects to be away updates their tickets before leaving. An unplanned absence of more than 24 hours triggers the handoff below. Ownership lives in the board's Assignee field. Each ticket has one assignee and one branch, so a handoff moves both and never creates a second copy of the work.

| Situation | Who covers | What happens |
|---|---|---|
| Nurzhan away for 24 h | Abilkhaiyr | Abilkhaiyr continues DIP-45, DIP-48, DIP-49 and DIP-51. If a Nurzhan ticket is due inside the absence, Abilkhaiyr becomes its assignee and continues on the same `dip-<n>-<slug>` branch. VPS steps in DIP-50 wait, because only Nurzhan runs them (`CLAUDE.md`, Deploy). Merges of Abilkhaiyr's pull requests wait for the approval |
| Abilkhaiyr away for 24 h | Nurzhan | Nurzhan continues DIP-44, DIP-46, DIP-47 and DIP-50. A frontend ticket moves to Nurzhan only with Abilkhaiyr's consent noted on the ticket, because `CLAUDE.md` assigns `frontend/` to Abilkhaiyr. Merges of Nurzhan's pull requests wait for the approval |
| Either member blocked by the other | The blocked member | Moves to their next To Do ticket. The WIP limit of 2 per person means at most 2 open tickets ever need a handoff |

The ruleset has no bypass, so a 24-hour absence pauses merges, not work. The team accepts that delay. Weakening the rule would break the zero-direct-push criterion (SC2 in [CHARTER.md](CHARTER.md)).

A handoff comment on the ticket holds five fields:

```
Branch: dip-<n>-<slug>    Last pushed commit: <sha>
Done so far:
Next step:
Blockers or open questions:
```

## Board and traceability

**Board.** YouTrack project `DIP`, https://indexing-system.youtrack.cloud/projects/DIP, set up in DIP-45.

| Column | Entry rule | Limit |
|---|---|---|
| Charter & Setup | Planning and governance tickets for the iteration start (DIP-44, DIP-45) | none |
| To Do (MVP) | Ticket maps to an MVP row and has acceptance criteria, an assignee, a priority, a CLO tag and a due date | none |
| In Progress | Branch `dip-<n>-<slug>` pushed | 4 in the column, 2 per person (shown by the Assignee swimlane) |
| Review / QA | Pull request open, `gate` running, reviewer is the other member | none |
| Done | Pull request squash-merged with one approval and a green `gate`. A ticket without a pull request is Done when the other member has checked the attached evidence | none |

**Fields.** Assignee (one person). Priority, P1 or P2. CLO tag (multi-select), CLO1, CLO3 or both. Due date.

**Traceability chain.** Every change follows the same five links:

1. A charter objective or success criterion names the need.
2. A YouTrack ticket `DIP-<n>` holds it, with acceptance criteria. YouTrack assigns the key.
3. The work happens on branch `dip-<n>-<slug>`, cut from an up-to-date `main`.
4. The pull request is titled `DIP-<n>: <message>`, and its body follows `.github/pull_request_template.md`.
5. The squash merge writes one commit, `DIP-<n>: <message> (#<PR>)`, on `main`, and the ticket gets the pull request link.

**Repository layout.**

```
.github/        pull_request_template.md; workflows/gate.yml (DIP-47)
backend/        FastAPI app, SQL migrations, pytest suites
frontend/       Vue 3 client, vitest guards, vercel.json
integration/    enrichment/ (Node.js OAI-PMH enrichment)
eval/           hypotheses, queries, judging files, results/*.json
deploy/         Compose, nginx route, smoke.sh, runbook
docs/           REPORT.md, stages/, design/, lit/; CHARTER, MVP, PRIOR_WORK, RACI (DIP-44, DIP-45)
diagrams/       Mermaid sources, exports, mockups
scripts/        check.sh (the gate), check_paths.sh
```

**Branching rules.** `main` changes only through a squash-merged pull request with one approval and a green `gate` check. Force-push and deletion of `main` are blocked. The branch is deleted after merge. Tags `pre-defense-*`, `final-pre-defense` and `clo-baseline` are frozen by the `freeze-predefense-tags` ruleset.

**Audit commands.** A reviewer can rerun these from a clone at any time. The first two print `0` or nothing when the rule held. The last two list the ticket keys to compare with the board and the rules of the `main` ruleset.

```bash
# commits on main after the baseline that did not come from a pull request
git log --first-parent --format=%s clo-baseline..origin/main | grep -cvE '^DIP-[0-9]+: .+ \(#[0-9]+\)$'

# pull requests merged in the iteration without an approval from someone other than the author
gh pr list --state merged --base main --search "merged:>=2026-12-09" --limit 100 \
  --json number,author,reviews \
  --jq '.[] | .author.login as $a | select(([.reviews[] | select(.state=="APPROVED" and .author.login != $a)] | length) == 0) | .number'

# ticket keys used on main in the iteration, to compare with the board
git log --format=%s clo-baseline..origin/main | grep -oE '^DIP-[0-9]+' | sort -u

# the main ruleset: rule types and the (empty) bypass list
gh api repos/nurzhqn0/indexing-system/rulesets --jq '.[] | select(.target=="branch") | .id' \
  | xargs -I{} gh api repos/nurzhqn0/indexing-system/rulesets/{} --jq '{rules: [.rules[].type], bypass: .bypass_actors}'
```

Run against the baseline history, the first two commands catch the old practice. The range `pre-defense-1..clo-baseline` shows 5 commits without a pull request, and pull requests #1 to #4 have no approval.
