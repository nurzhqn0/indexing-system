"""Article retrieval methods (B0, M1, M2, M3e, M3g) and RRF fusion (H, He, Hg, H4). Mirrors run_all in app/search.py."""
from pgvector.psycopg import register_vector

from app import gemini
from app.embed import encode
from app.normalize import normalize
from app.search import RRF_K, TOP, rrf

CHUNKS = 200  # top chunks taken before grouping to articles (max cosine over chunks)

SQL_B0 = """SELECT t.article_id, 1.0/(1+min(length(t.text_norm))) FROM article_texts t
            JOIN articles a USING (article_id)
            WHERE t.field = 'title' AND a.status = 'active' AND t.text_norm LIKE %s
            GROUP BY t.article_id ORDER BY 2 DESC LIMIT %s"""
SQL_FTS = """WITH q AS (SELECT to_tsquery('simple', %s) AS q)
             SELECT x.article_id, sum(x.r) s FROM (
                 SELECT t.article_id, max(ts_rank(t.tsv, q.q)) r FROM article_texts t, q
                 WHERE t.tsv @@ q.q GROUP BY t.article_id
                 UNION ALL
                 SELECT k.article_id, max(ts_rank(k.tsv, q.q)) FROM article_keywords k, q
                 WHERE k.tsv @@ q.q GROUP BY k.article_id) x
             JOIN articles a USING (article_id) WHERE a.status = 'active'
             GROUP BY x.article_id ORDER BY s DESC LIMIT %s"""
SQL_TRGM = """SELECT t.article_id, max(similarity(t.text_norm, %s)) s FROM article_texts t
              JOIN articles a USING (article_id)
              WHERE t.field = 'title' AND a.status = 'active'
              GROUP BY t.article_id HAVING max(similarity(t.text_norm, %s)) > 0.05
              ORDER BY s DESC LIMIT %s"""
# table names below are fixed constants, never user input
SQL_VEC = """SELECT article_id, max(s) m FROM (
                 SELECT c.article_id, 1 - (e.embedding <=> %s) s FROM {table} e
                 JOIN article_chunks c USING (chunk_id) {where} ORDER BY e.embedding <=> %s LIMIT %s) top
             JOIN articles a USING (article_id) WHERE a.status = 'active'
             GROUP BY article_id ORDER BY m DESC LIMIT %s"""


def b0(conn, q):
    return conn.execute(SQL_B0, (f"%{normalize(q)}%", TOP)).fetchall()


def fts(conn, q):
    toks = [t for t in normalize(q).split() if t]
    return conn.execute(SQL_FTS, (" | ".join(toks), TOP)).fetchall() if toks else []


def trgm(conn, q):
    n = normalize(q)
    return conn.execute(SQL_TRGM, (n, n, TOP)).fetchall()


def vector(conn, qvec, table, model=None):
    """Max cosine over each article's chunks. For the Gemini table only vectors of `model` are compared."""
    if qvec is None:
        return []
    sql = SQL_VEC.format(table=table, where="WHERE e.model = %s" if model else "")
    params = (qvec, *((model,) if model else ()), qvec, CHUNKS, TOP)
    with conn.transaction():   # SET LOCAL lasts for this transaction only
        conn.execute("SET LOCAL hnsw.ef_search = 200")
        return conn.execute(sql, params).fetchall()


def run_all_articles(conn, q, qvec_e5=None, qvec_g=None, rrf_k=RRF_K):
    """Every method for one query: {method: [(article_id, score)]}. Pass precomputed query vectors (eval) or None.
    A missing e5 vector is computed locally; a missing Gemini vector means M3g is empty."""
    register_vector(conn)
    if qvec_e5 is None:
        qvec_e5 = encode("e5-small", [q], "query")[0]
    r = {"B0": b0(conn, q), "M1": fts(conn, q), "M2": trgm(conn, q),
         "M3e": vector(conn, qvec_e5, "article_emb_e5"),
         "M3g": vector(conn, qvec_g, "article_emb_gemini", gemini.model_name())}
    r["H"] = rrf([r["M1"], r["M3e"], r["M3g"]], rrf_k)[:TOP]
    r["He"] = rrf([r["M1"], r["M3e"]], rrf_k)[:TOP]
    r["Hg"] = rrf([r["M1"], r["M3g"]], rrf_k)[:TOP]
    r["H4"] = rrf([r["M1"], r["M2"], r["M3e"], r["M3g"]], rrf_k)[:TOP]
    return r


METHODS = ("B0", "M1", "M2", "M3e", "M3g", "H", "He", "Hg", "H4")
USES_GEMINI = {"M3g", "H", "Hg", "H4"}


def search_articles(conn, q, method="H", limit=10):
    """Returns (ranked [(article_id, score)], degraded_reason, per-method rank maps for the base methods).
    degraded_reason is None, "query_embed_failed" or "no_gemini_vectors" (only for methods that use Gemini)."""
    qg = gemini.embed_query(q) if method in USES_GEMINI else None
    runs = run_all_articles(conn, q, qvec_g=qg)
    reason = None
    if method in USES_GEMINI:
        if qg is None:
            reason = "query_embed_failed"
        elif not runs["M3g"]:
            reason = "no_gemini_vectors"
    ranks = {m: {aid: i for i, (aid, _) in enumerate(runs[m], 1)} for m in ("M1", "M2", "M3e", "M3g")}
    return runs[method][:limit], reason, ranks
