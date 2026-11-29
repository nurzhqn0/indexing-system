"""Embed every journal (all its titles joined) or every article chunk and store vectors in pgvector.

    python -m app.build_embeddings e5-small                         # journals (registry)
    python -m app.build_embeddings articles [--model e5|gemini|both]
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector

from app.embed import encode, text_hash

DSN = os.environ.get("DATABASE_URL", "postgresql://registry:registry@localhost:5433/registry")


def run(model: str = "e5-small"):
    with psycopg.connect(DSN) as conn:
        register_vector(conn)
        cur = conn.cursor()
        cur.execute("""SELECT t.journal_id, string_agg(t.title, ' | ' ORDER BY t.title_id) || ' | ' || coalesce(j.subject_raw, '')
                       FROM journal_titles t JOIN journals j USING (journal_id) GROUP BY t.journal_id, j.subject_raw ORDER BY 1""")
        rows = cur.fetchall()
        vecs = encode(model, [t for _, t in rows], "passage")
        cur.execute("DELETE FROM journal_embeddings WHERE model=%s", (model,))
        for (jid, t), v in zip(rows, vecs):
            cur.execute("INSERT INTO journal_embeddings(journal_id, model, embedding, text_hash) VALUES (%s,%s,%s,%s)", (jid, model, v, text_hash(t)))
    print(f"embedded {len(rows)} journals with {model}, dim {vecs.shape[1]}")


def _missing(cur, table, model=None):
    """Chunks with no vector in `table` (for the Gemini table: none for this same model). Re-runs skip finished chunks."""
    sql = f"""SELECT c.chunk_id, c.text FROM article_chunks c   -- fixed table names
              WHERE NOT EXISTS (SELECT 1 FROM {table} e WHERE e.chunk_id = c.chunk_id{" AND e.model = %s" if model else ""})
              ORDER BY c.chunk_id"""
    cur.execute(sql, (model,) if model else ())
    return cur.fetchall()


def build_articles(which: str = "both", dsn: str = DSN) -> dict:
    from app import gemini
    out = {"date": time.strftime("%Y-%m-%d")}
    with psycopg.connect(dsn) as conn:
        register_vector(conn)
        cur = conn.cursor()
        out["chunks"] = cur.execute("SELECT count(*) FROM article_chunks").fetchone()[0]
        if which in ("e5", "both"):
            t0, rows = time.time(), _missing(cur, "article_emb_e5")
            if rows:
                vecs = encode("e5-small", [t for _, t in rows], "passage")
                cur.executemany("INSERT INTO article_emb_e5(chunk_id, embedding) VALUES (%s,%s) ON CONFLICT (chunk_id) DO UPDATE SET embedding = EXCLUDED.embedding",
                                [(cid, v) for (cid, _), v in zip(rows, vecs)])
            out["e5"] = {"model": "intfloat/multilingual-e5-small", "dims": 384, "new": len(rows), "seconds": round(time.time() - t0, 1)}
            conn.commit()
        if which in ("gemini", "both"):
            if not os.environ.get("GEMINI_API_KEY"):
                gemini.load_env()
            if not os.environ.get("GEMINI_API_KEY"):
                out["gemini"] = {"status": "pending key"}
            else:
                try:
                    gemini.ensure_model()
                    model = gemini.model_name()
                    t0, rows = time.time(), _missing(cur, "article_emb_gemini", model)

                    def save(start, vecs):   # commit after every batch: a later failure keeps earlier batches
                        cur.executemany("INSERT INTO article_emb_gemini(chunk_id, model, embedding) VALUES (%s,%s,%s) ON CONFLICT (chunk_id) DO UPDATE SET model = EXCLUDED.model, embedding = EXCLUDED.embedding",
                                        [(cid, model, v) for (cid, _), v in zip(rows[start:start + len(vecs)], vecs)])
                        conn.commit()
                    if rows:
                        gemini.embed_documents([t for _, t in rows], on_batch=save)
                    out["gemini"] = {"model": model, "dims": gemini.DIMS, "mode": gemini.mode(), "new": len(rows),
                                     "seconds": round(time.time() - t0, 1), "tokens": None}
                except gemini.GeminiError as e:   # message is already key-redacted
                    out["gemini"] = {"status": "failed", "error": str(e)[:300], "mode": gemini.mode()}
        out["vectors"] = {"e5": cur.execute("SELECT count(*) FROM article_emb_e5").fetchone()[0],
                          "gemini": cur.execute("SELECT count(*) FROM article_emb_gemini").fetchone()[0]}
    p = Path(__file__).resolve().parents[2] / "eval" / "results" / f"{out['date']}_embed_articles.json"
    p.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("target", nargs="?", default="e5-small", help="'articles', or a journal model name (e5-small)")
    ap.add_argument("--model", choices=["e5", "gemini", "both"], default="both")
    args = ap.parse_args()
    if args.target == "articles":
        build_articles(args.model)
    else:
        run(args.target)
