# Design System Master File

> **LOGIC:** When building a specific page, first check `docs/design/pages/[page-name].md`.
> If that file exists, its rules **override** this Master file.
> If not, strictly follow the rules below.

---

**Project:** KZ Scholar Search
**Generated:** 2026-11-13 07:46:10
**Category:** Research Lab / University Department
**Design Dials:** Variance 3/10 (Centered / Minimal) | Motion 3/10 (Subtle) | Density 6/10 (Standard)

---

## Global Rules

### Color tokens

Source of truth: `frontend/src/styles/tokens.css` (primitives -> semantic -> component). Light is the default; dark follows `prefers-color-scheme`; `[data-theme="light"|"dark"]` on `<html>` overrides. `src/styles/contrast.test.js` enforces WCAG contrast in both themes.

| Semantic token | Light | Dark | Use |
|---|---|---|---|
| `--color-bg` | `#F8FAFC` | `#0A1626` | page background |
| `--color-surface` | `#FFFFFF` | `#0E1E33` | cards, inputs |
| `--color-surface-2` | `#F1F5F9` | `#152B47` | subtle fills, table stripes |
| `--color-fg` | `#0F172A` | `#F8FAFC` | body text |
| `--color-fg-muted` | `#475569` | `#CBD5E1` | secondary text |
| `--color-border` | `#CBD5E1` | `#2C527F` | dividers and card outlines only (1.5-2:1, decorative) |
| `--color-border-strong` | `#64748B` | `#6A92BD` | boundaries of form controls and other UI that must be seen (>= 3:1, WCAG 1.4.11) |
| `--color-placeholder` | `#64748B` | `#94A3B8` | placeholder text (>= 4.5:1 on bg and surface; never the only label) |
| `--color-disabled-fg` / `--color-disabled-bg` | `#64748B` / `#E2E8F0` | `#94A3B8` / `#152B47` | disabled controls; WCAG exempts disabled text, but kept >= 3:1 so it stays readable |
| `--color-primary` / `--color-on-primary` | `#1E3A5F` / `#FFFFFF` | `#8FAED0` / `#0A1626` | primary fills |
| `--color-primary-hover` / `-active` | `#152B47` / `#0E1E33` | `#B7CBE3` / `#DCE6F2` | hover and pressed fills; `on-primary` text stays >= 4.5:1 |
| `--color-link` | `#2563EB` | `#93C5FD` | links, secondary actions |
| `--color-accent` / `--color-on-accent` | `#A16207` / `#FFFFFF` | `#FACC15` / `#0A1626` | the single main action per screen |
| `--color-accent-hover` / `-active` | `#854D0E` / `#713F12` | `#FDE047` / `#FEF08A` | hover and pressed fills; `on-accent` text stays >= 4.5:1 |
| `--color-success`, `-fg`, `-bg` | `#15803D`, `#166534`, `#DCFCE7` | `#4ADE80`, `#86EFAC`, `#052E16` | status (icon + text, never colour alone) |
| `--color-warning`, `-fg`, `-bg` | `#C2410C`, `#9A3412`, `#FFEDD5` | `#FB923C`, `#FDBA74`, `#431407` | status (orange, deliberately not the accent hue) |
| `--color-danger`, `-on-danger`, `-fg`, `-bg` | `#DC2626`, `#FFFFFF`, `#B91C1C`, `#FEF2F2` | `#F87171`, `#0A1626`, `#FCA5A5`, `#450A0A` | errors, destructive |
| `--color-focus` | `#2563EB` | `#93C5FD` | focus ring (>= 3:1 on bg and surface) |
| `--color-focus-on-primary` | `#FFFFFF` | `#0A1626` | focus ring for controls inside primary-filled areas (>= 3:1 on `--color-primary`) |
| `--color-header` / `--color-on-header` | `#1E3A5F` / `#FFFFFF` | `#152B47` / `#F8FAFC` | header band: primary in light, a surface in dark so it is not the brightest area |
| `--color-header-hover` / `-active` | `#152B47` / `#0E1E33` | `#1E3A5F` / `#2C527F` | hover and current item in the header; `on-header` text stays >= 4.5:1 |
| `--color-focus-on-header` | `#FFFFFF` | `#93C5FD` | focus ring in the header (>= 3:1 on `--color-header`) |
| `--color-overlay` | `rgb(15 23 42 / .5)` | `rgb(2 6 23 / .7)` | modal / drawer backdrop |

Rules: use `--color-border-strong` (not `--color-border`) for any control boundary. `-fg` is for text on the matching `-bg`; the plain status colour is for icons and fills. Text pairs >= 4.5:1, UI pairs >= 3:1.

### Typography

- **Headings and article titles:** Source Serif 4 (variable, wght 200-900 and opsz 8-60 in each file), class `.serif`, `h1-h3`. Optical sizing is automatic (`font-optical-sizing: auto`, the browser default); do not override it.
- **UI and body:** Inter (variable weight 100-900).
- **Query language / code:** system monospace stack (`--font-mono`).
- **Mood:** calm, academic, high contrast.
- **Why not the skill's generated academic pair:** it has no Cyrillic. Kazakh letters (ә ғ қ ң ө ұ ү һ і) need the cyrillic-ext subset; both chosen families ship latin, latin-ext, cyrillic and cyrillic-ext.
- **Hosting:** self-hosted woff2 in `frontend/public/fonts/` (`<Family>-<subset>.woff2`), `font-display: swap`, unicode-range per subset, SIL OFL licences next to the files. No Google Fonts requests at runtime. Preload `Inter-latin` and `Inter-cyrillic` (done in U2).
- Note: U+04B0/04B1 (Ұ ұ) and U+0406/0456 (І і) live in the `cyrillic` subset; the other Kazakh letters live in `cyrillic-ext`.

| Step | Size | Line height | Use |
|---|---|---|---|
| `--text-xs` | 12px | 16px | captions, badges |
| `--text-sm` | 14px | 20px | secondary text, table cells, labels |
| `--text-base` | 16px | 1.6 | body |
| `--text-lg` | 18px | 28px | lead text, h4 |
| `--text-xl` | 20px | 28px | h3 |
| `--text-2xl` | 24px | 32px | h2 |
| `--text-3xl` | 32px | 40px | page titles |
| `--text-4xl` | 40px | 48px | home hero, h1 |

Reading column: `--reading-max: 70ch` (65-75 characters).

### Spacing scale (4px grid)

*Density: 6/10 - Standard*

| Token | Value | Token | Value |
|---|---|---|---|
| `--space-1` | 4px | `--space-7` | 32px |
| `--space-2` | 8px | `--space-8` | 40px |
| `--space-3` | 12px | `--space-9` | 48px |
| `--space-4` | 16px | `--space-10` | 64px |
| `--space-5` | 20px | `--space-11` | 80px |
| `--space-6` | 24px | `--space-12` | 96px |

### Radii, shadows, z-index, motion

| Group | Tokens |
|---|---|
| Radius | `--radius-sm` 4px, `--radius-md` 8px, `--radius-lg` 12px, `--radius-full` |
| Shadow (subtle) | `--shadow-1` hairline lift, `--shadow-2` cards/popovers, `--shadow-3` modals |
| z-index | `--z-base` 0, `--z-raised` 10, `--z-dropdown` 20, `--z-sticky` 40, `--z-modal` 100, `--z-toast` 1000 |
| Motion | `--dur-fast` 150ms, `--dur-base` 200ms, `--dur-slow` 250ms; `--ease-standard`, `--ease-out`; all durations ~0 under `prefers-reduced-motion: reduce` |

### Component tokens

`--control-h` 40px (`--control-h-sm` 32px), `--touch-min` 44px, `--card-padding` 24px, `--card-radius` 12px, `--badge-h` 24px, `--header-h` 64px, `--content-max` 1120px, `--sidebar-w` 280px, `--focus-ring` (2px solid `--color-focus`, offset 2px).

### Icons

- Lucide set (ISC licence, `frontend/src/components/icons/LICENSE-lucide.txt`), copied as Vue SFCs, no npm dependency.
- 24x24 viewBox, `stroke="currentColor"`, stroke-width 1.75, no fill, round caps and joins. Sizes: 16 inline, 20 buttons, 24 default.
- One component per icon (`IconSearch`, ...) built on `Icon.vue`; props `size`, `title`. Decorative by default (`aria-hidden="true"`); with `title` it becomes `role="img"` with a `<title>`.
- Icon-only buttons need an `aria-label`. Never use emoji as icons. Status = icon + text.
- Available: search, home, book-open, users, user, sparkles, message-circle, file-text, link, external-link, copy, check, x, chevron-down/up/left/right, filter, sliders, globe, sun, moon, monitor, menu, alert-triangle, info, loader.

### Theme and base styles

- `src/utils/theme.js` (storage key `kzss.theme`): `getTheme()`, `setTheme('light'|'dark'|'system')`, persisted in `localStorage`, sets `data-theme` on `<html>` (`system` removes it). Applied once in `main.js` before mount.
- `src/styles/base.css`: `@font-face`, reset, typography, focus ring, `.skip-link`, `.visually-hidden`, `.touch-target`, reduced-motion rule. Element-level rules are scoped to `html.ds` (set in `index.html`). The legacy `assets/styles.css` is gone; every style comes from tokens and scoped component CSS.

---

## Component specs (token-based)

```css
.btn-primary {            /* one per screen */
  background: var(--color-accent); color: var(--color-on-accent);
  min-height: var(--control-h); padding: 0 var(--space-6);
  border-radius: var(--control-radius); font-weight: 600; cursor: pointer;
  transition: background-color var(--dur-base) var(--ease-standard);
}
.btn-secondary {
  background: transparent; color: var(--color-primary);
  border: 1px solid var(--color-primary);
  min-height: var(--control-h); padding: 0 var(--space-6); border-radius: var(--control-radius);
}
.card {
  background: var(--color-surface); border: var(--card-border);
  border-radius: var(--card-radius); padding: var(--card-padding); box-shadow: var(--shadow-1);
}
.input {
  min-height: var(--control-h); padding: 0 var(--control-px);
  background: var(--color-surface); color: var(--color-fg);
  border: 1px solid var(--color-border-strong); border-radius: var(--control-radius);
}
.input::placeholder { color: var(--color-placeholder); }
.input:disabled { color: var(--color-disabled-fg); background: var(--color-disabled-bg); }
.modal-overlay { background: var(--color-overlay); z-index: var(--z-modal); }
.modal { background: var(--color-surface); border-radius: var(--card-radius); box-shadow: var(--shadow-3); max-width: 560px; width: 90%; }
```

Hover and focus never shift layout (no scale or translate). Focus uses the global ring from `base.css`.

**Input surface rule:** inputs, selects and textareas always sit on `--color-surface` (placeholder is only 4.34:1 on `--color-surface-2` in light). Never place a form control on a `surface-2` fill; the gallery follows this. Control boundaries use `--color-border-strong`, dividers use `--color-border`.

---

## Style Guidelines

**Style:** Minimalism & Swiss Style

**Keywords:** Clean, simple, spacious, functional, white space, high contrast, geometric, sans-serif, grid-based, essential

**Best For:** Enterprise apps, dashboards, documentation sites, SaaS platforms, professional tools

**Key Effects:** Subtle hover (200-250ms), smooth transitions, sharp shadows if any, clear type hierarchy, fast loading

### Page Pattern

**Pattern Name:** Search-first home + results/detail pages

- **Strategy:** the home page is one large search field with a scope switch (Articles | Journals | Authors | Ask AI), example queries, a stat strip from `/health` and three "how it works" cards. Results pages use a filter sidebar (bottom sheet on mobile) and result cards; detail pages use a single reading column plus a metadata sidebar.
- **CTA placement:** exactly one primary (accent) action per screen: the search submit on home and results, "Ask" on Ask AI.
- **Section order (home):** header > hero search > examples > stat strip > how it works > footer with project and data sources.

---

## Motion

CSS transitions only (no GSAP, no new runtime dependencies). Hover/focus 150-250ms using `--dur-*` and `--ease-standard`; no layout-shifting transforms; no scroll-reveal. Loaders only for waits over ~300ms. `prefers-reduced-motion: reduce` collapses durations to ~0.

---

## Anti-Patterns (Do NOT Use)

- ❌ Low hierarchy
- ❌ no publication filtering
- ❌ cluttered visuals

### Additional Forbidden Patterns

- ❌ **Emojis as icons** — Use SVG icons (Heroicons, Lucide, Simple Icons)
- ❌ **Missing cursor:pointer** — All clickable elements must have cursor:pointer
- ❌ **Layout-shifting hovers** — Avoid scale transforms that shift layout
- ❌ **Low contrast text** — Maintain 4.5:1 minimum contrast ratio
- ❌ **Instant state changes** — Always use transitions (150-300ms)
- ❌ **Invisible focus states** — Focus states must be visible for a11y

---

## Pre-Delivery Checklist

Before delivering any UI code, verify:

- [ ] No emojis used as icons (use SVG instead)
- [ ] All icons from consistent icon set (Heroicons/Lucide)
- [ ] `cursor-pointer` on all clickable elements
- [ ] Hover states with smooth transitions (150-300ms)
- [ ] Light mode: text contrast 4.5:1 minimum
- [ ] Focus states visible for keyboard navigation
- [ ] `prefers-reduced-motion` respected
- [ ] Responsive: 375px, 768px, 1024px, 1440px
- [ ] No content hidden behind fixed navbars
- [ ] No horizontal scroll on mobile

---

## Component list (`src/components/ui/`)

- **Controls:** Button (primary, secondary, ghost, danger, loading state), TextField, SearchField, Textarea, Select, SegmentedControl, Checkbox. Visible labels, errors under the field, IME-safe Enter.
- **Display:** Chip, Badge (icon + text status), Card, Skeleton, EmptyState, ErrorState, Pagination, Tabs, Tooltip (focus and hover, `aria-describedby`).
- **Overlay:** Modal (focus trap, Esc, scroll lock, focus return).
- **Status:** ThemeToggle, LiveRegion (`aria-live`).

---

## Components: behaviour and keyboard map

All components live in `src/components/ui/` (import from `index.js`), use scoped styles with tokens only, take all text through props or slots, and work with or without `html.ds`. Dev gallery: `#/_ui` (only when `import.meta.env.DEV`); it adds `html.ds` while mounted. Local override hooks (not colour tokens): `--ui-focus`, `--ui-fg`, `--ui-hover-bg`, `--ui-active-bg` let a primary-filled band set the focus ring to `--color-focus-on-primary` for UiButton (see the gallery band).

| Component | Keyboard |
|---|---|
| UiButton | Tab focuses; Enter/Space activate (link variant: Enter). `disabled` buttons are not focusable; `loading` buttons and disabled links use `aria-disabled` (focus is kept) and swallow clicks. |
| UiField / UiInput / UiTextarea / UiSelect | Native: Tab, typing; select uses Arrow keys / Space / Enter / type-ahead. Label `for`, hint and error linked by `aria-describedby`; error has `role="alert"` only with `announce`. |
| UiSearchField | Enter submits (ignored while IME composing or keyCode 229); in `multiline`, Shift+Enter inserts a newline; Below 40rem the submit button is icon-only (label kept for screen readers) and the leading icon is hidden. Enter does nothing while `loading`. Tab reaches clear button (only when text exists) then the submit button. |
| UiSegmented | (`fill` prop: below 40rem the group fills the row, icons above short text; without it the group keeps its content width.) One Tab stop (the checked option). Arrow Left/Right/Up/Down move and select (wraps), Home/End first/last. `role="radiogroup"` + `role="radio"`. |
| UiCheckbox | Tab; Space toggles. Indeterminate is set via the DOM property. |
| UiChip / UiChipList | Link/button chips: Tab, Enter (button also Space). Remove button: Tab, Enter/Space. "+n" disclosure: Tab, Enter/Space, `aria-expanded`. |
| UiCard (interactive) | Tab to the slotted link; a single focus ring surrounds the card. Enter follows the link. |
| UiPagination | Tab through prev, page numbers, next; Enter/Space activates. Prev/next use `aria-disabled` (focus is kept). Current page has `aria-current="page"`. Hidden when `pages <= 1`; below 40rem it shows prev, `n / N`, next so it never wraps (screen readers get "Page n of N" from `pageLabel` + `ofLabel`). |
| UiTabs | One Tab stop (active tab), then into the panel (`tabindex=0`). Arrow Left/Right move and activate (wraps), Home/End. |
| UiTooltip | Centre-aligned by default and can clip near a viewport edge: callers near the edge pass `align="start"` or `align="end"`. Shows on hover and on focus of the trigger; Esc (document-level, also while only hovering) hides it until focus/pointer leaves; a visible tooltip consumes the Esc so a surrounding modal stays open. `align` start|center|end keeps it inside the viewport. Keyboard focus (`:focus-visible`) opens it, a mouse click does not pin it. Trigger gets `aria-describedby` through the scoped slot `describedby`. |
| UiModal | Opens with focus on the first control inside the body (close button if none, never a footer button); Tab/Shift+Tab are trapped; Esc and overlay click close; focus returns to the opener; body scroll is locked. Use `v-model:open`. `placement="bottom"` is the mobile sheet. |
| UiThemeToggle | Same as UiSegmented (light / dark / system); persists via `utils/theme.js`. |
| UiBadge, UiAlert, UiEmptyState, UiSkeleton, UiHighlight, UiLiveRegion | Not interactive. Alert: `role="alert"` for danger, `role="status"` otherwise. Skeleton is `aria-hidden`; wrap the area in `aria-busy="true"`. LiveRegion is debounced (`delay`, default 400 ms). |

## U2 shell

- `index.html` has `class="ds"`, an inline script that applies `kzss.theme` (light|dark) and `kzss.lang` before first paint, preloads for `Inter-latin` and `Inter-cyrillic`, and light/dark `theme-color` metas.
- Shell in `src/components/shell/`: `AppShell` (skip link, sticky `AppHeader`, `<main id="main" tabindex="-1">`, `AppFooter`). Controls placed directly on the header band get `--focus-ring` / `--ui-focus` set to `--color-focus-on-header`; controls on a surface fill (segmented groups, the search box) keep the normal ring.
- Language switch is `UiSegmented` without `fill`.
- **Header search** appears only on the article, author and stats pages (every other page has its own search box; the home page has the hero). Its visible text is a real `<label for="hdr-q">` (the drawer copy uses `for="drawer-q"`); the field placeholder repeats it. The label is visible from `85rem`, screen-reader-only between `72rem` and `85rem`.
- **Breakpoints:** below `72rem` the header is brand + menu button and the nav, language, theme, status and search live in a bottom-sheet drawer (`UiModal`). From `72rem` it is one row: brand, nav (text only), optional search, tools. Nav icons return at `100rem` only on pages without the header search; with the search shown the wordmark is the logo alone between `72rem` and `80rem` (its name stays for screen readers). Measured (U3): the search input is at least 200px wide at 1152, 1280, 1440 and 1920 in en/ru/kk, always one row.
- **API status** (header, drawer, footer) has three states: `Checking` (neutral loader icon; `apiConnected === null`, before `/health` answers), `Online`, `Offline`. Status is always icon + text. Code treats `null` as not connected when choosing API versus client engine.

## U3 home page

`src/pages/HomePage.vue`, route `home`; section order: hero, examples, stat strip, how it works.

- **Hero:** visible `<h1 id="page-title">` (Source Serif, `--text-3xl`), one-line subtitle, then the search block in a column no wider than `48rem`: `UiSegmented` with `fill` and icons for the scope (Articles | Journals | Authors | Ask AI), a `UiField` whose visible label changes with the scope ("Search articles", "Find a journal", "Find an author", "Ask a question"), `UiSearchField` (`multiline` only for Ask AI), a one-line language hint, and three example chips for the scope.
- **One primary:** the field's submit is the only accent button (label per scope: Search, Find, Find, Ask). Enter submits; in Ask AI Shift+Enter inserts a newline. The cards' links are plain text links.
- **Scope in the URL:** `#/?scope=journals|authors|ask` (articles is the default and omitted, unknown values fall back to articles); switching the scope navigates to the same home route with the new query (one publication, no request). Parsed in `utils/hashRoute.js`, mapped to targets in `utils/homeScopes.js`.
- **Submit targets:** articles to `#/articles?mode=simple&q=`, journals to `#/journals?q=`, authors to `#/authors?q=`, Ask AI to `#/ask?q=` (prefill only: the Ask page has its own Ask button and nothing calls the LLM from home or on reload; a hint under the field says so). An empty query opens the page without `q`.
- **Examples:** written by us, per UI language, kept in `src/utils/demoInputs.js` (`HOME_EXAMPLES`) and checked by `noEvalNames.test.js`: typed words are absent from `eval/`, Ask questions have Jaccard below 0.35 against `eval/rag_questions.jsonl`. A chip fills the field and, except in Ask AI, submits.
- **Stat strip:** journals, indexed articles and author name forms come from `/health` (shared through `useRegistry`, one fetch), formatted with `Intl.NumberFormat` for the UI language. While `/health` is pending: skeleton blocks (`aria-busy`); when it fails: only the line "Counts unavailable offline", never fake numbers.
- **How it works:** three `UiCard`s (hybrid multilingual search, author name unification, cited answers), each with icon, h3, two lines and one stretched text link to Articles, Authors or Ask AI. Stacked below `64rem`, three columns from `64rem`.
- **Responsive:** at 375px the scope switch is equal columns with the icon above the text, the submit is icon-only (label kept for screen readers), no horizontal scroll.

## U4 results pages

Pages in `src/pages/` (`ArticlesPage`, `JournalsPage`, `JournalStatusPage`, `JournalStatsPage`), shared parts in `src/components/results/` (`ResultsLayout`, `ActiveFilters`, `ResultCount`, `ResultSkeleton`, `PageIntro`, `ArticleCard`, `ArticleFacets`, `JournalResults`, `JournalModal`). Pure helpers in `src/utils/`: `queryBuilder`, `resultFilters`, `queryTerms`, `rankWhy`, `registryStats`; composables `useDelayedFlag` (skeleton only after 300 ms) and `useMediaQuery`.

- **Layout:** h1, search block, active-filter chips, toolbar (count, sort/export), body. From `64rem` the filters are a 280px sticky sidebar and apply live; below it a "Filters" button (with a count badge) opens a `UiModal placement="bottom"` sheet whose filters apply on "Apply" (the page keeps a draft and resets it each time the sheet opens). Simple article search has no facets, so no filter panel.
- **Articles:** `UiSegmented` Simple | Advanced; simple has "Search options" (method with plain-word labels `mp_*`, result count); advanced has a monospace field, a query-builder chip row (inserts at the caret, focus stays in the field, `mousedown` is not allowed to steal it), a help disclosure and sort. Syntax errors are inline (`UiField` error with `role="alert"`, the caret block is part of `aria-describedby`). Facets are toggle chips (`UiChip` gained an optional `pressed` prop = `aria-pressed`); a selected facet is an `AND` clause in the query and shows as a removable chip. Cards: serif title with `UiHighlight`, authors, journal, year, language badge, DOI, up to 5 keyword chips (links to a quoted search), "Why this result" disclosure (simple mode).
- **Journals:** a real `<table>` with caption from `75rem`, cards below; row click or Enter on the title button opens the modal. Status page: callout (`UiAlert`) plus journal card or suggestions. Stats: counts and level bars computed from the registry list (`computeRegistryStats`), each bar has a text label and value.
- **Examples** used by these pages live in `utils/demoInputs.js` (`ADVANCED_EXAMPLES`, `STATUS_SAMPLES`; home examples are reused) and are checked by `noEvalNames.test.js`.
- The legacy section components and their CSS are gone.

## U5 detail pages

`src/pages/ArticlePage.vue`, `AuthorPage.vue`, `AuthorsPage.vue` (the authors list/search replaced the legacy `AuthorsSection`). Shared: `composables/useDetail.js` (one GET per load, abort and stale-response guard, error `{status,text}`), pure helpers `utils/citation.js` (`formatCitation`, more than 6 authors: first 6 + "et al."/"и др."/"т.б."), `clipboard.js` (`copyText`: Clipboard API, then `execCommand`, never throws), `backNav.js` (`canGoBack`), `articleText.js` (decodes `&nbsp;`, `&lt;` ... in harvested text; never HTML).

- **Article:** one column up to `--reading-max` (title serif h1, authors as chips, abstract at `--text-lg`, keyword chips that open a quoted search); from `64rem` the metadata card is a sticky `22rem` sidebar, below it the card follows the abstract. Language switch (`UiSegmented`) lists only languages present, defaults UI language, then `primary_lang`, then first, and never refetches; `lang` attributes are set on title and abstract. Actions: copy citation, copy DOI, with a visible "Copied" state, a status line and a `UiLiveRegion` message (also for failure).
- **Author:** name h1, Cyrillic form, stat chips; "Name forms" card (list with counts, or one plain sentence when there is one form); frequent coauthors card (hidden when empty); papers as a year timeline (`<ol>`, null year last). Below `64rem` the cards come before the papers (DOM order = visual order).
- **Both:** one stable `<h1 id="page-title">` (visually hidden until data arrives) so route focus survives loading; skeleton after 300 ms; 404 `UiEmptyState` with link; other errors `UiAlert` with Retry; back button only when `canGoBack()`.
- **Authors list:** `ResultsLayout` with a labelled `UiSearchField`, result cards (name link, Cyrillic form, up to 3 variant chips with "+n", paper count, journals), examples from `HOME_EXAMPLES[lang].authors`.

## U6 Ask AI page

`src/pages/AskPage.vue` (replaces `AskSection`), `components/ask/AnswerPanel.vue` and `AnswerParts.vue`, pure helpers in `utils/askAnswer.js` (`answerBlocks`, `markerSources`, `sourcesByN`, `formatAnswerForCopy`, `pushRecent`). `assets/styles.css` is removed.

- **Guarantees kept:** one `POST /api/ask` per submit (only a hash state produced by this page's own `submit()` starts a request), none on load, reload, back or forward; a new submit or Cancel aborts the old request; `askCache` restores the answer on Back; 45 s timeout; 503 shows a `UiAlert` with a button to article search (question capped at 300 characters); 422 shows the server text; abort is silent; `splitAnswer` rules unchanged; no `v-html` (the answer is plain text, entities decoded with `decodeEntities`).
- **Question card:** visible `UiField` label, multiline `UiSearchField` (Enter or Ctrl/Cmd+Enter asks, Shift+Enter newline), hint line "n / 500 · key help", an inline error (icon + text, `role="alert"` after a submit) when shorter than 3 or longer than 500 characters. Example chips ask right away (hint says so). "Recent questions": last 5 answered questions of the session (module-level list, deduplicated, newest first); a chip fills the box and restores the cached answer with no request.
- **Loading:** status text, elapsed seconds (hidden from screen readers; the status text is the live part), Cancel, `UiSkeleton`, no fake steps.
- **Answer:** light markdown from the model (`**bold**`, `-` lists, paragraphs) is rendered as `<strong>`, `<ul>`, `<p>`. `[n]` markers are small links (`aria-label` "Source n: title") to `#/article/:id`; hover or focus marks the source card with `aria-current` and a thicker edge. From `64rem` two columns (answer `--reading-max`, sources 24rem sticky, scrolls inside when taller than the viewport); below, stacked. Badges (icon + text) for not covered, no valid citation, reduced retrieval, cut off, invalid citations removed; permanent AI note; model and latency in a quiet footer; "Copy answer" (answer plus numbered sources, plain text, `copyText`, visible and announced confirmation or failure).

## U7 accessibility and responsive behaviour

Final state of the redesign. Document title: `<page> · KZ Scholar Search`; article and author pages use the article title or author name instead of the page part (`utils/docTitle.js`, pages emit `title`). Detail pages `lang`-tag the title and abstract. The dev gallery (`#/_ui`) is DEV-only and absent from the production bundle.

The minimum target is 24 CSS px, increasing to 44 px for coarse pointers. Inline citation links reserve their own width and line height, so neighbouring numbers have separate hit areas. Article titles, author names, paper links and source links wrap inside the available width. The 404 action uses a secondary button so the header search stays the only primary action.

Segmented controls change foreground and background together. With reduced motion enabled, transitions are disabled and animations run once for at most 0.01 ms. The page applies the saved theme before first paint. The browser's `theme-color` follows the OS setting.

For layout widths, keyboard checks, fixtures and screenshot steps, see the [frontend guide](../../frontend/README.md#screenshots-and-browser-checks) and [U7](../stages/U7.md).
