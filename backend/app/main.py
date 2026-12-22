import os

import psycopg
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.normalize import parse_issn
from app.ratelimit import Limits, RateLimiter
from app.routes_articles import router as articles_router
from app.routes_ask import router as ask_router
from app.routes_authors import router as authors_router
from app.search import search
from app.title_match import LISTED_SQL, REMOVED, find_journal, has_issn

DSN = os.environ.get("DATABASE_URL", "postgresql://registry:registry@localhost:5433/registry")
app = FastAPI(title="КОКСНВО registry search (prototype)",
              dependencies=[Depends(RateLimiter(Limits.from_env()))])

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(articles_router)

app.include_router(authors_router)

app.include_router(ask_router)

DETAIL = """SELECT j.journal_id, j.publisher, j.is_itcs, s.list_level, s.status, s.inclusion_raw,
            (SELECT title FROM journal_titles t WHERE t.journal_id=j.journal_id ORDER BY title_id LIMIT 1)
            FROM journals j JOIN journal_status s USING (journal_id) WHERE j.journal_id = ANY(%s)"""


@app.get("/health")
def health():
    with psycopg.connect(DSN) as c:
        count = lambda t: c.execute(f"SELECT count(*) FROM {t}").fetchone()[0]   # fixed table names
        return {"status": "ok", "journals": count("journals"),
                "articles": count("articles"), "author_variants": count("author_variants")}


@app.get("/api/search")
def api_search(q: str = Query(..., min_length=1, max_length=200),
               method: str = Query("hybrid", pattern="^(hybrid|fts|trgm|vector|ilike)$"),
               limit: int = Query(10, ge=1, le=50)):
    if parse_issn(q):
        raise HTTPException(501, "ISSN lookup needs enrichment data (REPORT 2.6); not in this prototype")
    with psycopg.connect(DSN) as conn:
        hits = search(conn, q, method, limit=limit)
        ids = [j for j, _ in hits]
        rows = {r[0]: r for r in conn.execute(DETAIL, (ids,)).fetchall()}
    return {"query": q, "method": method, "results": [
        {"journal_id": j, "score": round(float(s), 5), "title": rows[j][6], "publisher": rows[j][1],
         "list_level": rows[j][3], "status": rows[j][4], "inclusion": rows[j][5], "it_cs": rows[j][2]}
        for j, s in hits]}


@app.get("/api/journals/{journal_id}")
def api_journal_detail(journal_id: int):
    with psycopg.connect(DSN) as conn:
        j = conn.execute(
            """SELECT j.journal_id, j.publisher, j.subject_raw, j.is_itcs,
                      s.list_level, s.status, s.inclusion_raw, s.order_raw,
                      v.source_ref, v.source_date
               FROM journals j
               JOIN journal_status s USING (journal_id)
               LEFT JOIN import_versions v USING (version_id)
               WHERE j.journal_id = %s""", (journal_id,)
        ).fetchone()
        if not j:
            raise HTTPException(404, "Journal not found")
        titles = conn.execute(
            """SELECT title_id, lang, title, alias_type
               FROM journal_titles
               WHERE journal_id = %s ORDER BY title_id""", (journal_id,)
        ).fetchall()
        return {
            "journal_id": j[0],
            "publisher": j[1],
            "subject": j[2],
            "is_itcs": j[3],
            "level": j[4],
            "status": j[5],
            "inclusion": j[6],
            "order": j[7],
            "source_ref": j[8],
            "source_date": str(j[9]) if j[9] else "2026-09-15",
            "titles": [{"title_id": t[0], "lang": t[1], "title": t[2], "alias_type": t[3]} for t in titles],
            "history": [
                {"date": str(j[9]) if j[9] else "2026-09-15", "change": f"Level {j[4]} in {j[8]}"},
                {"date": j[6], "change": f"Included by order {j[7]}"}
            ]
        }


@app.get("/api/status")
def api_status(q: str = Query(..., min_length=1, max_length=1000)):
    if has_issn(q):
        raise HTTPException(501, "ISSN lookup needs enrichment data (REPORT 2.6); not in this prototype")
    with psycopg.connect(DSN) as conn:
        journal_id = find_journal(conn.execute(LISTED_SQL).fetchall(), q)
        if journal_id is None:
            hits = search(conn, q, "hybrid", limit=10)
            ids = [j for j, _ in hits]
            rows = {r[0]: r for r in conn.execute(DETAIL, (ids,)).fetchall()}
            suggestions = [
                {"journal_id": j, "score": round(float(s), 5), "title": rows[j][6], "level": rows[j][3]}
                for j, s in hits if j in rows and not REMOVED.search(rows[j][6])
            ][:5]
            return {
                "found": False,
                "recommended": False,
                "as_of": "2026-09-15",
                "suggestions": suggestions,
                "disclaimer": "Reflects the imported list, not an official certificate."
            }
        row = conn.execute(
            """SELECT j.journal_id, j.publisher, j.is_itcs, s.list_level, s.status, s.inclusion_raw, s.order_raw,
                      (SELECT title FROM journal_titles t WHERE t.journal_id=j.journal_id ORDER BY title_id LIMIT 1)
               FROM journals j JOIN journal_status s USING (journal_id) WHERE j.journal_id = %s""", (journal_id,)
        ).fetchone()
        return {
            "found": True,
            "recommended": True,
            "level": row[3],
            "status": row[4],
            "journal_id": row[0],
            "title": row[7],
            "publisher": row[1],
            "is_itcs": row[2],
            "score": 1.0,
            "as_of": "2026-09-15",
            "source": {"order_ref": row[6], "document": "Перечень КОКСНВО МНВО РК"},
            "disclaimer": "Reflects the imported list, not an official certificate."
        }
