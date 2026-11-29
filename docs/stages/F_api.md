# Backend API contract for the frontend stages (F0–F4)
> Status: contract. Commit: DIP-37.

Taken from `backend/app/routes_articles.py`, `routes_authors.py`, `routes_ask.py`, `rag.py` and `app/query/`. If the code and this file disagree, the code wins: report the mismatch, do not change the backend in an F stage.

## Error bodies (three shapes)
| shape | when |
|---|---|
| `{"detail": [{"loc", "msg", "type"}, ...]}` | 422 validation errors (FastAPI) |
| `{"detail": "<string>"}` | HTTPException: 400, 404, 422, 503 |
| `{"error": "<message>", "position": <int>}` | 400, `/api/articles/advanced` only. `position` is a 0-based character offset into `query` |

## GET /api/articles/search
- Params:
  - `q`: 1–300 chars, required. Blank gives 422 `"q must not be blank"`.
  - `method`: one of `B0 M1 M2 M3e M3g H He Hg H4`, default `H`.
  - `limit`: 1–50, default 10.
- Returns `{query, method, degraded: bool, degraded_reason: null|"query_embed_failed"|"no_gemini_vectors", results: [ArticleCard & {ranks: {M1?, M2?, M3e?, M3g?: int}}]}`.
  - A key in `ranks` is present only if that method returned the article. Ranks start at 1.
- **ArticleCard:** `article_id` int, `title` str|null, `title_lang` str|null, `authors` [{`author_id` int|null, `display_name` str}], `year` int|null, `journal` str|null, `source_key` str (`aitu`|`enu`), `doi` str|null, `url` str|null, `keywords` [str], `score` float.
- **Latency:** methods M3g, H, Hg and H4 call Gemini for the query vector, with a 2 s deadline. If that fails, `degraded=true` and the results come from the remaining methods.

## GET /api/articles/advanced
- Params:
  - `query`: required. At most 1000 chars (the lexer enforces this).
  - `sort`: `relevance` (default) or `date`.
  - `page`: ≥ 1.
  - `size`: 1–100, default 20.
- Returns `{query, total, page, results: [ArticleCard] (no ranks), facets: {year: [{value: int|null, count}], source: [{source_key, journal_id, journal, count}], lang: [{value: "en"|"ru"|"kk", count}]}, notes}`.
  - The page count is `ceil(total/size)`; `size` is not echoed back.
  - Facets cover all matches, not just the current page. The language counts can sum to more than `total`.
- **Errors:** 400 `{error, position}`. A query that takes too long gives `{"error":"query too expensive","position":0}`.
- **Grammar:**
  - Field codes: `TITLE`, `ABS`, `KEY`, `TITLE-ABS-KEY`, `TITLE-ABS`, `AUTH` (alias `AUTHOR-NAME`), `SRCTITLE`, `DOI`, `LANGUAGE(english|russian|kazakh|en|ru|kk)`, `PUBYEAR op YYYY` (op is one of `= > < >= <=`, with no parentheses).
  - Operators: `AND`, `OR`, `AND NOT`, and an implicit AND between terms.
  - `"phrases"` and bare words search TITLE-ABS-KEY.
  - Wildcard: `*` at the end of a word only, with at least 3 characters before it.
- **Examples:**
  - Valid:
    - `TITLE-ABS-KEY("neural network") AND PUBYEAR > 2022`
    - `SRCTITLE(astana) AND NOT KEY(removed)`
    - `LANGUAGE(kazakh)`
  - Errors:
    - `TITLE((broken` gives position 13.
    - `LANGUAGE(french)` gives position 9.

## GET /api/articles/{article_id}
Returns:
```
{article_id, source_key, doi, url, pub_date, year, volume, issue, status, primary_lang,
 titles: {lang: str}, abstracts: {lang: str}, keywords: {lang: [str]},
 authors: [{author_id, display_name}],
 journal: null | {journal_id, title, publisher, level, status}}
```
- 404 `{"detail":"Article not found"}`.

## GET /api/authors
- Params: `q` (1–100 chars), `limit` (1–100, default 20). If `q` cleans to nothing, you get 400 `{"detail":"Empty query"}`.
- Returns `{query, results: [{author_id, display_name, cyr_display: str|null, variants: [str], paper_count, journals: [str]}]}`.
- Matching works across Latin and Cyrillic and in either name order.

## GET /api/authors/{author_id}
- Returns the same fields as the list, with two differences:
  - `variants` is `[{raw_name, papers}]` here, a **different type** from the list endpoint.
  - It adds `papers: [{article_id, title, year, journal, doi, url, coauthors: [{author_id, display_name}]}]` (year descending) and `top_coauthors: [{author_id, display_name, papers}]` (at most 10).
- 404 `{"detail":"Author not found"}`.

## POST /api/ask
- Body `{"question": str}`: 3–500 characters after stripping, otherwise 422.
- Returns:
```
{question, lang: "en"|"ru"|"kk"|"unknown", degraded, degraded_reason,
 answer: str, citations: [{n, article_id, title, year, journal, doi, url}],
 retrieved: [article_id], invalid_citations: [int], grounded: bool,
 not_covered: bool, not_covered_midtext: bool, truncated: bool,
 model: str|null, meta, latency_ms: int}
```
- **Citations in `answer`:**
  - `[n]` refers to `retrieved[n-1]`. Use `citations[].n` to map it to an article.
  - `[a-b]` and `[a, b]` can also appear.
  - Bracketed numbers from 1900 to 2100 are years, not citations.
- **`citations`:** sorted, no duplicates, cited numbers only.
- **`grounded`:** equals `citations.length > 0 || not_covered`.
- **503** `{"detail": "LLM unavailable: ... Retrieval still works on /api/articles/search."}`: the LLM is unavailable or no API key is set.
- **Latency:** up to about 42 s in the worst case, so the client timeout must be 45 s. The response is not streamed.
