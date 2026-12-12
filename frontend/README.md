# Frontend (Vue 3 + Vite)

KZ Scholar Search: article search, journal registry, authors and Ask AI over two OJS journals and the 243-journal Committee registry.

## Run
1. Start PostgreSQL with `docker compose up -d` from the repository root. With the registry and article data imported, run `cd backend && .venv/bin/uvicorn app.main:app --port 8000`.
2. In a second terminal run `cd frontend && npm ci && npm run dev`. Open http://localhost:5173. Vite proxies `/api` and `/health` to port 8000.
3. From `frontend/`, run `npm test` for the offline Vitest suite, `npm run build` for the production files in `dist/`, and `npm audit` for the dependency report.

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
- See the [design system](../docs/design/MASTER.md) for tokens, keyboard behaviour and page layouts.

## API contract
See `docs/stages/F_api.md` (response shapes, error bodies, advanced-query grammar).

## Demo
Keep the private walkthrough at `docs/demo_script.md` outside Git. The public inputs live in [demoInputs.js](src/utils/demoInputs.js) and the Ask examples in [translations.js](src/i18n/translations.js). Run `npm test -- src/i18n/noEvalNames.test.js` from `frontend/`. Only the Markdown consistency check skips when the local script is absent. The checks against evaluation data still run.

## Screenshots and browser checks
1. Open a route above in the development server. In Chrome DevTools, toggle the device toolbar, set the viewport to 1440 then 375 CSS pixels, and use **Capture full size screenshot** in each theme. Wait for fonts and results. Check all four home scopes, both article modes, empty/error states, journal filters and status, detail pages, open dialogs and the mobile drawer.
2. Repeat layout checks at 1920, 1152 and 768 px in English, Russian and Kazakh. Enable touch emulation on narrow screens. At 1280 px check 200% browser zoom and 150% text separately. Check reduced motion, keyboard focus below the sticky header, Escape and focus return. Reload with a saved theme opposite to the OS setting.
3. For automated checks, keep DevTools scripts and captures under `/tmp/kzss-work/u7/`. Stub Ask with [the answer fixture](src/pages/__fixtures__/ask_answer.json) to avoid live calls. Use the [U7 checklist](../docs/stages/U7.md) for the thresholds. After building, `rg -l '#/_ui|_Gallery|UI gallery \(dev only\)' dist` should find no matches.

## Accessibility notes
Skip link, one `h1` per page (`#page-title`, focused on route change), labelled landmarks, visible focus ring, `prefers-reduced-motion`, `prefers-color-scheme` plus a manual theme switch (stored in `localStorage`, applied before first paint), touch targets of 24 px (44 px with a coarse pointer), contrast checked by `src/styles/contrast.test.js`. The document title shows the article or author name on detail pages.
