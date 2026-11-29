"""S6: pooled relevance judging for topic queries, system-blind.
Pool = union of the top 10 of all nine systems (B0, M1, M2, M3e, M3g, H, He, Hg, H4) plus the exploratory M1-and and H-and.
It refuses to write unless every system can run (Gemini vectors and query vectors must exist): pooling is done once.
Writes eval/judging/pool_rater1.csv and pool_rater2.csv (query_id, query, article_id, title_en, abstract_en_short, relevance)
with rows shuffled per rater (system hidden) and eval/judging/pool_index.json (pooled-by bookkeeping, not shown to raters).

RE-POOLING: only if the query set or a system changes. Running again keeps labels already typed into the rater CSVs
(matched by query_id + article_id) and adds new rows empty; re-run qrels.py afterwards. Never re-pool after raters started if the
systems changed: raters must see one pool.
`cd backend && .venv/bin/python ../eval/pool.py`
`pool.py --refresh-hash` only rewrites queries_sha256 (topic lines hash) in the existing pool_index.json."""
import csv
import hashlib
import json
import random

from evalcommon import JUDGING, QUERIES, load_queries, connect, query_vectors, run_all_systems

SEED = 12345
DEPTH = 10
RATERS = ("rater1", "rater2")
EXPLORATORY = ["M1-and", "H-and"]  # post-hoc, pooled too so that the raters judge their top-10 as well
COLS = ["query_id", "query", "article_id", "title_en", "abstract_en_short", "relevance"]


def topic_queries_sha256(path=QUERIES) -> str:
    """Hash of the topic-query lines only (raw lines, in file order), so author/other query changes do not make the pool stale."""
    lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip() and json.loads(l)["type"] == "topic"]
    return hashlib.sha256(("\n".join(lines) + "\n").encode("utf-8")).hexdigest()


def refresh_index_hash(index_path=None, queries_path=QUERIES):
    """Rewrite only queries_sha256 in pool_index.json with the topic-lines hash (no re-pooling; rows/order untouched)."""
    index_path = index_path or JUDGING / "pool_index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    index["queries_sha256"] = topic_queries_sha256(queries_path)
    index_path.write_text(json.dumps(index, indent=1), encoding="utf-8")
    return index["queries_sha256"]


def read_labels(path):
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {(r["query_id"], r["article_id"]): r["relevance"] for r in csv.DictReader(f) if r["relevance"].strip()}


def article_display(conn, ids):
    out = {}
    for aid, lang, field, text in conn.execute(
            "SELECT article_id, lang, field, text FROM article_texts WHERE article_id = ANY(%s)", (list(ids),)):
        d = out.setdefault(aid, {})
        rank = {"en": 0, "ru": 1, "kk": 2}.get(lang, 3)
        if field not in d or rank < d[field][0]:
            d[field] = (rank, lang, text)
    res = {}
    for aid, d in out.items():
        t, a = d.get("title"), d.get("abstract")
        title = t[2] if t and t[1] == "en" else (f"[{t[1]}] {t[2]}" if t else "")
        ab = a[2][:500] if a and a[1] == "en" else (f"[{a[1]}] {a[2][:500]}" if a else "")
        res[aid] = (title, ab)
    return res


def main():
    import sys
    if "--refresh-hash" in sys.argv:  # update queries_sha256 of the existing pool_index.json only (no DB, no re-pooling)
        print("queries_sha256 (topic lines) =", refresh_index_hash())
        return
    from app.article_search import METHODS
    topics = [q for q in load_queries() if q["type"] == "topic"]
    conn = connect()
    e5, g, pending = query_vectors(conn, topics)
    if g is None:
        raise SystemExit(f"refusing to pool: a system is missing ({pending}). Pooling is done once, on all systems.")
    systems = list(METHODS) + EXPLORATORY
    pooled = {}
    for i, q in enumerate(topics):
        runs = run_all_systems(conn, q["q"], e5[i], g[i])
        missing = [s for s in systems if not runs[s]]
        if missing and len(missing) == len(systems):
            raise SystemExit("refusing to pool: no system returned anything")
        for s in systems:
            for aid, _ in runs[s][:DEPTH]:
                pooled.setdefault((q["id"], aid), set()).add(s)
    disp = article_display(conn, {a for _, a in pooled})
    qtext = {q["id"]: q["q"] for q in topics}
    keys = sorted(pooled)
    for r_i, rater in enumerate(RATERS):
        path = JUDGING / f"pool_{rater}.csv"
        old = read_labels(path)
        rows = [{"query_id": qid, "query": qtext[qid], "article_id": aid, "title_en": disp[aid][0],
                 "abstract_en_short": disp[aid][1], "relevance": old.get((qid, str(aid)), "")} for qid, aid in keys]
        random.Random(SEED + r_i).shuffle(rows)
        JUDGING.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLS)
            w.writeheader()
            w.writerows(rows)
    index = {"queries_sha256": topic_queries_sha256(), "depth": DEPTH, "systems_pooled": systems,
             "n_topic_queries": len(topics), "n_pairs": len(keys),
             "pooled_by": {f"{qid}|{aid}": sorted(s) for (qid, aid), s in pooled.items()}}
    (JUDGING / "pool_index.json").write_text(json.dumps(index, indent=1), encoding="utf-8")
    print(f"pooled {len(keys)} (query, article) pairs for {len(topics)} topic queries; systems {systems}")


if __name__ == "__main__":
    main()
