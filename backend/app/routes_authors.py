"""Author search and author pages (S2)."""
import os

import psycopg
from fastapi import APIRouter, HTTPException, Query

from app.authors import clean_name, query_keys, translit

DSN = os.environ.get("DATABASE_URL", "postgresql://registry:registry@localhost:5433/registry")
router = APIRouter()

JOURNAL = """COALESCE((SELECT title FROM journal_titles t WHERE t.journal_id = a.journal_id
                       ORDER BY title_id LIMIT 1), a.source_key)"""


_INI_ALT = {"k": "kh", "h": "kh", "u": "ui", "i": "ui"}    # K/Kh and Yu/U digraph pairs


def _author_cards(conn, ids):
    """Result cards for author ids, in the given order. Counts use active articles only."""
    if not ids:
        return []
    base = {r[0]: r for r in conn.execute(
        "SELECT author_id, display_name, cyr_display FROM authors WHERE author_id = ANY(%s)", (ids,))}
    names = {}
    for aid, name in conn.execute(
            """SELECT v.author_id, v.clean_name FROM author_variants v
               LEFT JOIN article_authors aa USING (variant_id)
               LEFT JOIN articles a ON a.article_id = aa.article_id AND a.status = 'active'
               WHERE v.author_id = ANY(%s)
               GROUP BY v.author_id, v.clean_name ORDER BY count(a.article_id) DESC, v.clean_name""", (ids,)):
        names.setdefault(aid, []).append(name)
    papers = {r[0]: r[1] for r in conn.execute(
        """SELECT v.author_id, count(DISTINCT aa.article_id) FROM author_variants v
           JOIN article_authors aa USING (variant_id) JOIN articles a USING (article_id)
           WHERE v.author_id = ANY(%s) AND a.status = 'active' GROUP BY 1""", (ids,))}
    journals = {}
    for aid, j in conn.execute(
            f"""SELECT DISTINCT v.author_id, {JOURNAL} FROM author_variants v
                JOIN article_authors aa USING (variant_id) JOIN articles a USING (article_id)
                WHERE v.author_id = ANY(%s) AND a.status = 'active' ORDER BY 1, 2""", (ids,)):
        journals.setdefault(aid, []).append(j)
    return [{"author_id": i, "display_name": base[i][1], "cyr_display": base[i][2],
             "variants": names.get(i, []), "paper_count": papers.get(i, 0),
             "journals": journals.get(i, [])} for i in ids if i in base]


def _search_ids(conn, q: str, limit: int):
    seen, readings = set(), []
    for key in query_keys(q):          # both name orders
        fk, ini = key.split("|")
        pre = fk.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        readings.append((fk, pre, _INI_ALT.get(ini, ini) if ini else None))
    rows = []
    for fk, pre, inis in readings:
        # exact family first, then family prefix; with an initial it must match the variant's initial
        rows += conn.execute(
            """SELECT v.author_id,
                      min(CASE WHEN v.family_key = %(fk)s THEN 0 ELSE 1 END) AS rank,
                      count(a.article_id) AS n
               FROM author_variants v
               LEFT JOIN article_authors aa USING (variant_id)
               LEFT JOIN articles a ON a.article_id = aa.article_id AND a.status = 'active'
               WHERE v.author_id IS NOT NULL
                 AND (v.family_key = %(fk)s OR v.family_key LIKE %(pre)s)
                 AND (%(ini)s::text IS NULL OR position(split_part(v.match_key, '|', 2) in %(ini)s::text) > 0)
               GROUP BY v.author_id""", {"fk": fk, "pre": pre, "ini": inis}).fetchall()
    rows.sort(key=lambda r: (r[1], -r[2], r[0]))
    ids = [r[0] for r in rows if not (r[0] in seen or seen.add(r[0]))][:limit]
    if ids:
        return ids
    # typo fallback: trigram similarity on the transliterated names
    t = translit(clean_name(q).replace(",", " "))
    return [r[0] for r in conn.execute(
        """SELECT author_id FROM author_variants WHERE author_id IS NOT NULL AND similarity(translit, %s) > 0.3
           GROUP BY author_id ORDER BY max(similarity(translit, %s)) DESC, author_id LIMIT %s""",
        (t, t, limit))]


@router.get("/api/authors")
def search_authors(q: str = Query(..., min_length=1, max_length=100), limit: int = Query(20, ge=1, le=100)):
    if not clean_name(q):
        raise HTTPException(400, "Empty query")
    with psycopg.connect(DSN) as conn:
        return {"query": q, "results": _author_cards(conn, _search_ids(conn, q, limit))}


@router.get("/api/authors/{author_id}")
def author_detail(author_id: int):
    with psycopg.connect(DSN) as conn:
        cards = _author_cards(conn, [author_id])
        if not cards:
            raise HTTPException(404, "Author not found")
        a = cards[0]
        raw = conn.execute(
            """SELECT v.raw_name, count(a.article_id) FROM author_variants v
               LEFT JOIN article_authors aa USING (variant_id)
               LEFT JOIN articles a ON a.article_id = aa.article_id AND a.status = 'active'
               WHERE v.author_id = %s GROUP BY v.variant_id, v.raw_name ORDER BY 2 DESC, 1""", (author_id,)).fetchall()
        a["variants"] = [{"raw_name": r, "papers": n} for r, n in raw]
        rows = conn.execute(
            f"""SELECT a.article_id,
                       (SELECT t.text FROM article_texts t WHERE t.article_id = a.article_id AND t.field = 'title'
                        ORDER BY (t.lang = 'en') DESC, (t.lang = a.primary_lang) DESC, t.lang LIMIT 1),
                       a.year, {JOURNAL}, a.doi, a.url
                FROM articles a WHERE a.status = 'active' AND a.article_id IN
                  (SELECT aa.article_id FROM article_authors aa JOIN author_variants v USING (variant_id)
                   WHERE v.author_id = %s)
                ORDER BY a.year DESC NULLS LAST, a.article_id""", (author_id,)).fetchall()
        ids = [r[0] for r in rows]
        co = {}
        for art, cid, name in conn.execute(
                """SELECT aa.article_id, v.author_id, au.display_name FROM article_authors aa
                   JOIN author_variants v USING (variant_id) JOIN authors au USING (author_id)
                   WHERE aa.article_id = ANY(%s) AND v.author_id <> %s ORDER BY aa.article_id, aa.position""",
                (ids, author_id)):
            co.setdefault(art, []).append({"author_id": cid, "display_name": name})
        top = {}
        for lst in co.values():
            for c in {c["author_id"]: c for c in lst}.values():
                top.setdefault(c["author_id"], [c["display_name"], 0])[1] += 1
        a["papers"] = [{"article_id": r[0], "title": r[1], "year": r[2], "journal": r[3], "doi": r[4],
                        "url": r[5], "coauthors": co.get(r[0], [])} for r in rows]
        a["top_coauthors"] = [{"author_id": i, "display_name": n, "papers": c} for i, (n, c) in
                              sorted(top.items(), key=lambda kv: (-kv[1][1], kv[0]))[:10]]
        return a
