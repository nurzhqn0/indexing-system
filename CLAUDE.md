# indexing-system: working rules for Claude

Diploma project: an intelligent indexing and search system for Kazakh academic journals.
- Registry: the 243 Committee (КОКСНВО) journals, searched by name. This exists in `backend/app/search.py`.
- Article index: every paper's metadata from two OJS journals, harvested over OAI-PMH:
  - Scientific Journal of Astana IT University
  - Bulletin of L.N. Gumilyov ENU, Math/CS/Mechanics series (`bulmathmc.enu.kz`)
- Search over articles:
  - Scopus-style advanced query
  - hybrid FTS + e5-small + Gemini Embedding 2 fused by RRF
  - author pages with Cyrillic/Latin name unification
  - RAG answers with citations

Focus is backend and AI. The frontend (`frontend/`, Vue 3) belongs to the teammate.
Frontend stages `docs/stages/F*.md` are built by agents with the teammate's consent; they follow the existing frontend conventions (`<script setup>`, global `styles.css`, `t` prop for i18n, no new runtime dependencies).

## Harness: stage loop
Stage specs live in `docs/stages/S*.md`. For each stage:
1. The main session (Opus) sends the spec to the **implementer** agent (`.claude/agents/implementer.md`, Sonnet).
2. The **reviewer** agent (`.claude/agents/reviewer.md`, Opus, read-only) reviews the diff and returns PASS/FAIL.
3. On FAIL, the findings go back to the implementer. At most 2 fix rounds, then escalate to the user.
4. The main session runs the stage's Verification section itself.
5. The user commits as `DIP-<n>: <message>` from their own account. Agents never commit.

## Commands
```
docker compose up -d                               # Postgres 16 + pgvector on :5433
cd backend && .venv/bin/python -m pytest -q        # all tests (db tests need docker)
bash scripts/check.sh                              # what agents must run before reporting
cd backend && .venv/bin/uvicorn app.main:app --port 8000
```
DSN: `DATABASE_URL`, defaulting to `postgresql://registry:registry@localhost:5433/registry`.
Secrets go in `.env` (git-ignored): `GEMINI_API_KEY`. Never print or commit them.

## Rules
- **SQL**: parameterized only.
- **Tests**: no network calls. Tests that need the DB are marked `@pytest.mark.db`.
- **Harvesting**: ≥3 s between requests, 35 s timeout, 2 retries, every request logged with a SHA-256 of the body. Never store OAI admin e-mails. Raw XML goes to `data/raw/`, which is git-ignored.
- **Data**: only public article metadata (titles, abstracts, keywords, author names as published). No other personal data.
- **Evaluation integrity**:
  - Hypotheses and thresholds in `eval/HYPOTHESES_*.md` are fixed before any run and never changed afterwards.
  - Never tune on eval queries.
  - Paper and report numbers come only from `eval/results/*.json`.
  - AI-drafted queries and labels are marked `"source": "ai_draft"` until the team reviews them.
- **Disk** is nearly full (about 6 GB free). Don't download extra local models. Check `df -h` before heavy work.
- Don't edit `docs/REPORT.md` or `supplementary/` unless the user asks.
