# QazCite · Intelligent System for Indexing Academic Journals (КОКСНВО МНВО РК)

[Open the live application](https://maqala.nurzhqn.com) · [Project charter](docs/CHARTER.md) · [Prior work](docs/PRIOR_WORK.md) · [MVP](docs/MVP.md) · [Responsibilities (RACI)](docs/RACI.md) · [YouTrack](https://indexing-system.youtrack.cloud/projects/DIP)

Diploma project, group SE-2421. Researchers can check a journal’s status on Kazakhstan’s Committee list and find articles across Kazakh, Russian and English. The interface is called KZ Scholar Search.

RU: Разработка интеллектуальной системы индексации научных журналов, рекомендованных Комитетом по обеспечению качества в сфере науки и высшего образования МНВО РК.

KZ: ҚР Ғылым және жоғары білім министрлігінің сапаны қамтамасыз ету комитеті ұсынған ғылыми журналдарды индекстеуге арналған интеллектуалды жүйе.

## Scope agreed on 2026-11-11

- **Journal registry.** Search the 243 journals in the 15 September 2026 Committee list by title, check the recommendation level and filter to the 15 IT and computer science journals. Results describe the imported edition. The Committee makes official decisions.
- **Article index.** The OAI-PMH importer collects public metadata from the Scientific Journal of Astana IT University and the Mathematics, Computer Science, Mechanics series of the Bulletin of L.N. Gumilyov ENU. Coverage is limited to these two journals. The index uses titles, abstracts, keywords and published author names.
- **Retrieval.** Article search combines PostgreSQL full-text results with separate rankings from multilingual e5-small and Gemini Embedding 2 using reciprocal rank fusion. Advanced search supports field expressions, Boolean operators and facets. Author pages group Cyrillic and Latin name variants.
- **Ask AI.** Answers cite indexed articles and flag questions outside the collection. The journal pages can fall back to a bundled registry offline. Articles, authors and Ask AI require the API.

## Team
| Name | Role |
|---|---|
| Nurzhan Izimbetov | Backend & Search Core Engineer: architecture, database, FastAPI, hybrid search, performance, deployment |
| Abilkhaiyr Sarsenbay | Frontend & Data Integration Engineer: Vue client, user scenarios, registry data preparation and synchronisation |
| Symbat Nurgaliyeva, PhD | Supervisor |

## Repository layout

| Path | Contents |
|---|---|
| [backend/](backend/) | FastAPI, OAI-PMH import, author matching, search, Ask AI, SQL migrations and pytest |
| [frontend/](frontend/) | Vue 3 and Vite client, translations, design system and Vitest |
| [integration/enrichment/](integration/enrichment/) | Node.js journal enrichment prototype and offline tests |
| [supplementary/](supplementary/) | Committee spreadsheet for the registry import |
| [eval/](eval/) | Evaluation queries, judgments, metrics and recorded results |
| [deploy/](deploy/) | Production Compose configuration, smoke checks and manual deployment guide |
| [scripts/](scripts/) | Local gate and path guard |
| [.github/](.github/) | Pull request template and Actions workflow |
| [docs/](docs/) and [diagrams/](diagrams/) | [Report](docs/REPORT.md), [stage specifications](docs/stages/README.md), [design](docs/design/MASTER.md), [bibliography](docs/lit/references.bib) and diagrams |

## Local development

Use Python 3.12, Node.js 24, Docker Compose and Bash. From the repository root, install the dependencies and initialise the schema.

```bash
docker compose up -d
python3.12 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
(cd backend && .venv/bin/python -m app.migrate)
(cd frontend && npm ci)
(cd integration/enrichment && npm ci)
```

The schema starts empty. For search and the database tests, use a development database with the registry, articles, author groups and embeddings imported. See [article import](docs/stages/S1.md), [authors](docs/stages/S2.md) and [embeddings](docs/stages/S4.md). Set `DATABASE_URL` for a separate test database. Keep API keys in ignored environment files.

Run each command in a separate terminal from the root.

```bash
(cd backend && .venv/bin/uvicorn app.main:app --port 8000)
(cd frontend && npm run dev)
```

Open [localhost:5173](http://localhost:5173). See the [frontend guide](frontend/README.md) for routes and tests. The first deployment follows the [deployment guide](deploy/README.md). After that, [backend CD](deploy/CD.md) deploys each approved merge.

## Contributing

1. Pick or create a [DIP ticket](https://indexing-system.youtrack.cloud/projects/DIP) first. Update `main` and create `dip-<n>-<slug>` with its key. Use your own GitHub account.
2. Run `bash scripts/check.sh` with the populated database online. Stage explicit paths and run `bash scripts/check_paths.sh`. Keep secrets and submission materials out of Git.
3. Use `DIP-<n>: <message>` for the commit and PR title. Open a PR against protected `main`, paste the full local output into the [template](.github/pull_request_template.md) and request the other team member’s review. CI skips database tests.
4. After approval and a green `gate`, squash merge, delete the feature branch and link the PR on the ticket before moving it to Done.

## Pre-defense tags
Each submission is an annotated tag on `main`, created once and never moved or deleted (protected by a repository ruleset):

| Tag | Stage | Submission notes |
|---|---|---|
| `pre-defense-1` | Pre-defense 1, 24 Oct 2026 | repository link, tag, completed work, known limitations, outstanding tasks |
| `pre-defense-2` | Pre-defense 2 | same |
| `final-pre-defense` | Final pre-defense | same |
