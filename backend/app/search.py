"""Retrieval methods B0, M1-M3 and fusion H1-H4 (REPORT sections 7.5, 9.3)."""
import numpy as np
from pgvector.psycopg import register_vector

from app.embed import encode
from app.normalize import normalize

TOP = 50
RRF_K = 60

SQL_B0 = """SELECT journal_id, 1.0/(1+min(length(title_normalized))) FROM journal_titles
            WHERE title_normalized LIKE %s GROUP BY journal_id ORDER BY 2 DESC LIMIT %s"""
SQL_FTS = """SELECT journal_id, max(ts_rank(to_tsvector('simple', title_normalized), q))
             FROM journal_titles, to_tsquery('simple', %s) q
             WHERE to_tsvector('simple', title_normalized) @@ q
             GROUP BY journal_id ORDER BY 2 DESC LIMIT %s"""
SQL_TRGM = """SELECT journal_id, max(similarity(title_normalized, %s)) s FROM journal_titles
              GROUP BY journal_id HAVING max(similarity(title_normalized, %s)) > 0.05
              ORDER BY s DESC LIMIT %s"""
SQL_VEC = """SELECT journal_id, 1 - (embedding <=> %s) FROM journal_embeddings
             WHERE model=%s ORDER BY embedding <=> %s LIMIT %s"""


def fts(conn, q):
    toks = [t for t in normalize(q).split() if t]
    if not toks:
        return []
    return conn.execute(SQL_FTS, (" | ".join(toks), TOP)).fetchall()


def b0(conn, q):
    return conn.execute(SQL_B0, (f"%{normalize(q)}%", TOP)).fetchall()


def trgm(conn, q):
    n = normalize(q)
    return conn.execute(SQL_TRGM, (n, n, TOP)).fetchall()


def vector(conn, q, model="e5-small", qvec=None):
    if qvec is None:
        qvec = encode(model, [q], "query")[0]
    return conn.execute(SQL_VEC, (qvec, model, qvec, TOP)).fetchall()


def rrf(lists, k=RRF_K):
    score = {}
    for lst in lists:
        for rank, (jid, _) in enumerate(lst, start=1):
            score[jid] = score.get(jid, 0.0) + 1.0 / (k + rank)
    return sorted(score.items(), key=lambda x: -x[1])


def convex(lists, weights):
    score = {}
    for lst, w in zip(lists, weights):
        if not lst:
            continue
        vals = np.array([s for _, s in lst], dtype=float)
        lo, hi = vals.min(), vals.max()
        for jid, s in lst:
            score[jid] = score.get(jid, 0.0) + w * ((s - lo) / (hi - lo) if hi > lo else 1.0)
    return sorted(score.items(), key=lambda x: -x[1])


def run_all(conn, q, model="e5-small", rrf_k=RRF_K, qvec=None):
    """All systems for one query. Returns {system_id: ranked [(journal_id, score)]}."""
    r = {"B0": b0(conn, q), "M1": fts(conn, q), "M2": trgm(conn, q),
         "M3": vector(conn, q, model, qvec)}
    r["H1"] = rrf([r["M1"], r["M2"], r["M3"]], rrf_k)
    r["H3"] = rrf([r["M1"], r["M3"]], rrf_k)   # without trigram
    r["H4"] = rrf([r["M1"], r["M2"]], rrf_k)   # without vector
    return r


def search(conn, q, method="hybrid", model="e5-small", limit=10):
    register_vector(conn)
    runs = run_all(conn, q, model)
    key = {"hybrid": "H1", "fts": "M1", "trgm": "M2", "vector": "M3", "ilike": "B0"}[method]
    return runs[key][:limit]
