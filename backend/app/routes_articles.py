"""Article endpoints: advanced (Scopus-style) search and the full article record."""
import os
from collections import Counter

import psycopg
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse

from app import article_search
from app.query import QuerySyntaxError, build_sql, compile_query, parse

DSN = os.environ.get("DATABASE_URL", "postgresql://registry:registry@localhost:5433/registry")
router = APIRouter()

_TITLE_LANG_ORDER = {"en": 0, "ru": 1, "kk": 2}


def _pick_title(titles: list[tuple[str, str]], primary: str | None):
    """titles = [(lang, text)]; prefer the article's primary language, then en/ru/kk."""
    if not titles:
        return None, None
    best = min(titles, key=lambda t: (t[0] != primary, _TITLE_LANG_ORDER.get(t[0], 9)))
    return best[1], best[0]


def article_summaries(conn, ids: list[int], scores: dict | None = None) -> list[dict]:
    """Result cards for the given article ids, in the order given. Reusable by other search endpoints."""
    if not ids:
        return []
    scores = scores or {}
    rows = conn.execute(
        """SELECT a.article_id, a.year, a.source_key, a.doi, a.url, a.primary_lang,
                  (SELECT title FROM journal_titles jt WHERE jt.journal_id = a.journal_id
                   ORDER BY title_id LIMIT 1)
           FROM articles a WHERE a.article_id = ANY(%s)""", (ids,)).fetchall()
    base = {r[0]: r for r in rows}
    titles, authors, keywords = {}, {}, {}
    for aid, lang, text in conn.execute(
            "SELECT article_id, lang, text FROM article_texts WHERE field = 'title' AND article_id = ANY(%s)",
            (ids,)):
        titles.setdefault(aid, []).append((lang, text))
    for aid, author_id, name in conn.execute(
            """SELECT aa.article_id, av.author_id, COALESCE(au.display_name, av.clean_name)
               FROM article_authors aa JOIN author_variants av USING (variant_id)
               LEFT JOIN authors au ON au.author_id = av.author_id
               WHERE aa.article_id = ANY(%s) ORDER BY aa.article_id, aa.position""", (ids,)):
        authors.setdefault(aid, []).append({"author_id": author_id, "display_name": name})
    for aid, kw in conn.execute(
            "SELECT article_id, keyword FROM article_keywords WHERE article_id = ANY(%s) ORDER BY lang, keyword",
            (ids,)):
        keywords.setdefault(aid, []).append(kw)
    out = []
    for aid in ids:
        if aid not in base:
            continue
        _, year, source_key, doi, url, primary, journal = base[aid]
        title, title_lang = _pick_title(titles.get(aid, []), primary)
        out.append({"article_id": aid, "title": title, "title_lang": title_lang,
                    "authors": authors.get(aid, []), "year": year, "journal": journal,
                    "source_key": source_key, "doi": doi, "url": url,
                    "keywords": keywords.get(aid, []),
                    "score": round(float(scores.get(aid, 0.0)), 5)})
    return out


def _facets(conn, rows) -> dict:
    years = Counter(r[1] for r in rows)
    sources = Counter((r[2], r[3]) for r in rows)
    # multi-valued: articles having a title/abstract in each language (same meaning as LANGUAGE())
    langs = Counter(dict(conn.execute(
        "SELECT lang, count(DISTINCT article_id) FROM article_texts WHERE article_id = ANY(%s) GROUP BY lang",
        ([r[0] for r in rows],)).fetchall()))
    jt = dict(conn.execute(
        """SELECT DISTINCT ON (journal_id) journal_id, title FROM journal_titles
           WHERE journal_id = ANY(%s) ORDER BY journal_id, title_id""",
        ([k[1] for k in sources if k[1] is not None],)).fetchall())
    return {
        "year": [{"value": y, "count": n} for y, n in sorted(years.items(), key=lambda x: (x[0] is None, -(x[0] or 0)))],
        "source": [{"source_key": s, "journal_id": j, "journal": jt.get(j), "count": n}
                   for (s, j), n in sorted(sources.items(), key=lambda x: -x[1])],
        "lang": [{"value": l, "count": n} for l, n in sorted(langs.items(), key=lambda x: -x[1])],
    }


@router.get("/api/articles/advanced")
def advanced(query: str = Query(..., max_length=20000),
             sort: str = Query("relevance", pattern="^(relevance|date)$"),
             page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100)):
    try:
        sql, params = build_sql(compile_query(parse(query)), sort)
    except QuerySyntaxError as e:
        return JSONResponse(status_code=400, content={"error": e.message, "position": e.position})
    try:
        with psycopg.connect(DSN) as conn:
            conn.execute("SET LOCAL statement_timeout = '2s'")   # inside the implicit transaction
            rows = conn.execute(sql, params).fetchall()
            start = (page - 1) * size
            page_rows = rows[start:start + size]
            results = article_summaries(conn, [r[0] for r in page_rows], {r[0]: r[5] for r in page_rows})
            facets = _facets(conn, rows)
    except psycopg.errors.QueryCanceled:
        return JSONResponse(status_code=400, content={"error": "query too expensive", "position": 0})
    return {"query": query, "total": len(rows), "page": page, "results": results, "facets": facets,
            "notes": {"facets.lang": "articles having text in each language; an article can count in "
                                     "several, so the sum may exceed total"}}


@router.get("/api/articles/search")
def search(q: str = Query(..., min_length=1, max_length=300),
           method: str = Query("H", pattern="^(" + "|".join(article_search.METHODS) + ")$"),
           limit: int = Query(10, ge=1, le=50)):
    q = q.strip()
    if not q:
        raise HTTPException(422, "q must not be blank")
    with psycopg.connect(DSN) as conn:
        ranked, reason, ranks = article_search.search_articles(conn, q, method, limit)
        results = article_summaries(conn, [a for a, _ in ranked], dict(ranked))
    for r in results:
        r["ranks"] = {m: ranks[m][r["article_id"]] for m in ranks if r["article_id"] in ranks[m]}
    return {"query": q, "method": method, "degraded": reason is not None, "degraded_reason": reason,
            "results": results}


@router.get("/api/articles/{article_id}")
def article_detail(article_id: int):
    with psycopg.connect(DSN) as conn:
        a = conn.execute(
            """SELECT article_id, source_key, doi, url, pub_date, year, volume, issue, status, primary_lang,
                      journal_id FROM articles WHERE article_id = %s""", (article_id,)).fetchone()
        if not a:
            raise HTTPException(404, "Article not found")
        texts = conn.execute(
            "SELECT lang, field, text FROM article_texts WHERE article_id = %s ORDER BY lang, field",
            (article_id,)).fetchall()
        kws = conn.execute(
            "SELECT lang, keyword FROM article_keywords WHERE article_id = %s ORDER BY lang, keyword",
            (article_id,)).fetchall()
        authors = article_summaries(conn, [article_id])[0]["authors"]
        journal = None
        if a[10] is not None:
            j = conn.execute(
                """SELECT j.journal_id, j.publisher, s.list_level, s.status,
                          (SELECT title FROM journal_titles t WHERE t.journal_id = j.journal_id
                           ORDER BY title_id LIMIT 1)
                   FROM journals j LEFT JOIN journal_status s USING (journal_id)
                   WHERE j.journal_id = %s""", (a[10],)).fetchone()
            if j:
                journal = {"journal_id": j[0], "title": j[4], "publisher": j[1], "level": j[2], "status": j[3]}
    by_lang = lambda field: {lang: t for lang, f, t in texts if f == field}
    kw_lang: dict = {}
    for lang, kw in kws:
        kw_lang.setdefault(lang, []).append(kw)
    return {"article_id": a[0], "source_key": a[1], "doi": a[2], "url": a[3],
            "pub_date": str(a[4]) if a[4] else None, "year": a[5], "volume": a[6], "issue": a[7],
            "status": a[8], "primary_lang": a[9],
            "titles": by_lang("title"), "abstracts": by_lang("abstract"), "keywords": kw_lang,
            "authors": authors, "journal": journal}
