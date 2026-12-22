# Stage specs

One spec per stage. Order of work: S (backend) → F (first frontend) → U (redesign) → D (deploy). P is the paper.
A spec has Goal, the work, and a Verification section that the main session runs. See `CLAUDE.md` for the workflow.
A new stage copies the shape of a finished one and gets the next free name. Update this table in the same PR.

| Spec | Title | Status | Commit |
| --- | --- | --- | --- |
| [S1](S1.md) | OAI-PMH harvest, article schema, import | done | DIP-37 |
| [S2](S2.md) | Author name unification (Cyrillic/Latin) + author API | done | DIP-37 |
| [S3](S3.md) | Scopus-style advanced query language on Postgres | done | DIP-37 |
| [S4](S4.md) | Dual embeddings (Gemini Embedding 2 + e5-small) + hybrid article search | done | DIP-37 |
| [S5](S5.md) | RAG answer with citations (core) | done | DIP-37 |
| [S6](S6.md) | Evaluation harness for the paper | done | DIP-37 |
| [S7](S7.md) | Final RMT paper + presentation (due 15 Nov) | paper work, outputs not in git | n/a |
| [F0](F0.md) | Frontend foundation (API helper, hash routing, tabs, vitest) | done | DIP-37 |
| [F1](F1.md) | Article search UI (simple + advanced) and article page | done | DIP-37 |
| [F2](F2.md) | Ask AI (RAG answers with clickable citations) | done | DIP-37 |
| [F3](F3.md) | Author search and author pages | done | DIP-37 |
| [F4](F4.md) | Integration, polish, demo script | done | DIP-37 |
| [F_api](F_api.md) | Backend API contract for the frontend stages (F0–F4) | contract | DIP-37 |
| [U0](U0.md) | Design system and tokens | done | DIP-37 |
| [U1](U1.md) | Shared UI component library | done | DIP-37 |
| [U2](U2.md) | App shell, navigation and routing | done | DIP-37 |
| [U3](U3.md) | Search-first home page (+ U2 carry-over fixes) | done | DIP-37 |
| [U4](U4.md) | Results pages (Articles and Journals) | done | DIP-37 |
| [U5](U5.md) | Detail pages (article and author) | done | DIP-37 |
| [U6](U6.md) | Ask AI page | done | DIP-37 |
| [U7](U7.md) | Accessibility, responsive and dark-mode QA; clean-up; docs | done | DIP-49 |
| [U8](U8.md) | Fix the design review findings | proposed, needs consent | n/a |
| [P1](P1.md) | IEEE Access–style layout, written in the builder (no external template) | paper work, outputs not in git | n/a |
| [P2a](P2a.md) | Final paper. Define terms and acronyms (text only) | paper work, outputs not in git | n/a |
| [P3](P3.md) | Final paper. Apply reference fixes + humanize the prose | paper work, outputs not in git | n/a |
| [P4](P4.md) | Checklist and criteria audit + page fit | paper work, outputs not in git | n/a |
| [P5a](P5a.md) | LLM judges fill the rater files, then the scoring pipeline runs | done | DIP-37 |
| [P5b](P5b.md) | Paper text for the LLM judges + read the new results | paper work, outputs not in git | n/a |
| [P5c](P5c.md) | Rule-based content analysis of RAG failures (qualitative part) | done (paper text not in git) | DIP-37 |
| [D1](D1.md) | Deploy (backend on a VPS, frontend on Vercel) | done 2026-12-09: `deploy/smoke.sh` PASS on `qazcite.nurzhqn.com` and `maqala.nurzhqn.com`, browser search and Ask checked, Gemini monthly spend cap $10 plus app daily caps (`backend/app/ratelimit.py`); nightly `pg_dump` and ask-log decision moved to DIP-52 | DIP-38, DIP-39, DIP-50 |
