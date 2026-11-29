# Frontend (Vue 3 + Vite)

KZ Scholar Search: article search, journal registry, authors and Ask AI over two OJS journals and the 243-journal Committee registry.

## Run
1. Start the backend on :8000: `cd backend && .venv/bin/uvicorn app.main:app --port 8000` (needs `docker compose up -d` for Postgres).
2. Start the frontend: `cd frontend && npm install && npm run dev`. It opens on http://localhost:5173 and proxies `/api` and `/health` to :8000.
3. Tests: `npm test` (vitest, no network). Production build: `npm run build` (into `dist/`).

Without the backend the journal pages (search, status check, statistics) fall back to the bundled 243-journal dataset (`src/data/fallback_registry.json`, searched by `utils/searchEngine.js`); articles, authors and Ask AI need the API and show an error state with Retry.

## Hash routes
| Route | Page |
|---|---|
| `#/` , `#/?scope=journals\|authors\|ask` | home: scope switch, one search box, examples, stat strip, how it works |
| `#/articles?q=&mode=simple\|advanced&method=&sort=&page=` | article search (simple hybrid or Scopus-style advanced) |
| `#/article/:id` | article page |
| `#/authors?q=` | author search |
| `#/author/:id` | author page |
| `#/ask?q=` | RAG question; opening the link only prefills the box, a click on Ask sends the request |
| `#/journals?q=&method=&level=&itcs=1&subject=` | registry search |
| `#/journals/status?q=` | status check (found / not found) |
| `#/journals/stats` | registry statistics |
| `#/_ui` | component gallery, **dev server only** (`import.meta.env.DEV`; not in the production bundle) |

Old links `#/search`, `#/status`, `#/registry` still work (aliases). Unknown hashes open the home page. Everything the user typed is in the hash (the one exception: the result count `limit` of simple article search resets to 10 on reload), so Back, Forward and reload restore the view.

## Structure
- `src/pages/` one file per route; `src/components/ui/` the design-system components (`Ui*`, exported from `index.js`); `src/components/shell|results|ask|icons/`; `src/utils/` pure helpers with vitest tests next to them; `src/composables/`; `src/i18n/translations.js` (kk, ru, en; `keys.test.js` checks parity and that no visible text is hard-coded); `src/styles/tokens.css` and `base.css`.
- No raw colours outside `tokens.css`, no `v-html`, no runtime dependency except Vue.
- Design system, tokens, component keyboard map and per-page rules: `docs/design/MASTER.md`.

## API contract
See `docs/stages/F_api.md` (response shapes, error bodies, advanced-query grammar).

## Demo
`docs/demo_script.md` is the 3-minute walkthrough with the exact, eval-free inputs (`src/utils/demoInputs.js`, checked by `src/i18n/noEvalNames.test.js`).

## Screenshots and browser checks
There is no browser-test dependency in the repo. The verification scripts used during the redesign drive headless Chrome over the DevTools pipe from `/tmp` (not committed). To take a screenshot by hand: run `npm run dev`, then open `http://localhost:5173/#/articles?mode=simple&q=robot` in a browser and use the device toolbar at 1440 and 375 px, light and dark (theme switch in the header or the OS setting).

## Accessibility notes
Skip link, one `h1` per page (`#page-title`, focused on route change), labelled landmarks, visible focus ring, `prefers-reduced-motion`, `prefers-color-scheme` plus a manual theme switch (stored in `localStorage`, applied before first paint), touch targets of 24 px (44 px with a coarse pointer), contrast checked by `src/styles/contrast.test.js`. The document title shows the article or author name on detail pages.
