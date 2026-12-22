---
name: design-flow
description: Seven-phase design process for this repo's Vue frontend - grill, brief, information architecture, tokens, tasks, build, review. Use when planning or changing a page or component in frontend/, or for a design review, UI critique, or screenshot check ("/design-flow review").
---

# Design flow

Adapted from [julianoczkowski/designer-skills](https://github.com/julianoczkowski/designer-skills) (Apache-2.0). The phases are the same. The files they read and write are ours.

`/design-flow <feature>` runs phases 1 to 6. `/design-flow <phase>` runs one phase, for example `/design-flow review`. Say which phases you skip and why.

`CLAUDE.md` decides who may edit `frontend/` and when to ask. A phase that edits `frontend/` needs a consented F or U stage. Review never edits it.

| # | Phase | Skip when | Writes |
|---|---|---|---|
| 1 | Grill | The request already has a done check | Answers, into the brief |
| 2 | Brief | Never | `docs/stages/U<n>.md` |
| 3 | Information architecture | No route, nav or page structure changes | A section of the same spec |
| 4 | Tokens | Existing tokens cover it (the usual case) | `frontend/src/styles/tokens.css`, `docs/design/MASTER.md` |
| 5 | Tasks | Never | The Tasks section of the spec |
| 6 | Build | Review only | `frontend/src/` |
| 7 | Review | Nothing is built | Findings, as a new `U<n>.md` or in the PR body |

## 1. Grill
Walk the decision tree one question at a time, and give a recommended answer with each. Look in `docs/design/MASTER.md`, `frontend/src/components/ui/` and the page itself first. Ask only what they do not answer. Cover who uses the page, the job they came for, what they must see first, every state (idle, loading, empty, error, offline), and what is out of scope.

## 2. Brief
Copy the shape of a finished stage (`docs/stages/U4.md`). Add the problem in the user's words, at most three principles that each settle a trade-off, a component table (exists, modify, new), and a Verification section with commands or observations that can fail. Add the row to `docs/stages/README.md`.

## 3. Information architecture
Start from the route table in `frontend/README.md` and `frontend/src/utils/hashRoute.js`. State the route and its query parameters, the content order for the page, the nav entry, and what Back, Forward and reload restore. Use the labels already in `frontend/src/i18n/translations.js`.

## 4. Tokens
Extend `tokens.css`, never replace it. A new colour token needs a light value, a dark value, a row in `MASTER.md` and a pair in `frontend/src/styles/contrast.test.js`.

## 5. Tasks
Vertical slices: each one is a piece of UI with its structure, style, states and three languages, and can be checked alone. Order by dependency, then by risk. Name the component each task reuses, modifies or adds.

## 6. Build
Follow Workflow in `CLAUDE.md`. Work from 375 px up. `MASTER.md` beats the upstream skill, which bans Inter, loads Google Fonts and picks a new aesthetic for each build. Here the aesthetic is settled: calm, Swiss, one accent action per screen.

## 7. Review
Judge what the user sees, then find the cause in code.

1. Start the backend, build outside the repo, and serve the build in the background. Run every command from the repo root:
   ```
   (cd frontend && npx vite build --outDir /tmp/kzss-work/dist --emptyOutDir)
   (cd frontend && npx vite preview --outDir /tmp/kzss-work/dist --port 4173 --strictPort)
   ```
2. Capture. Ask AI is answered from the test fixture, so no LLM call is made:
   ```
   node .claude/skills/design-flow/scripts/sweep.mjs --only '1280-light-en'
   ```
   Run one variant at a time, about a minute each: `768-light-en`, `375-light-en`, `1280-dark-en`, `375-dark-en`, `1280-light-kk`, `375-light-kk`, `1440-light-ru`, `1024-light-ru`, `375-light-ru`. Parallel runs are slower.
3. Open every screenshot. The printed measurements find overflow, text outside its box, small targets, failed API calls and console errors. They do not find weak hierarchy, misaligned pages or wrong content.
4. Check hierarchy, consistency across sibling pages, component reuse, states, responsive layout, accessibility, type, and dark mode against `MASTER.md`. Walk the flows a still image hides: Back with a dialog open, language switch mid-task, a filter that yields nothing.
5. Reproduce each finding, and give its `file:line`. Drop what you cannot reproduce.
6. Report **Must fix** (broken, inaccessible, or misleading), **Should fix** (inconsistent or missing state), **Could improve** (polish), and what works. Name the screenshot for each.

Screenshots stay in `/tmp/kzss-work/`, not in git.
