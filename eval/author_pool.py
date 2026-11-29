"""S6 / HA3: pooled human judging for author-search queries (replaces the circular automatic author qrels).
For each of the 20 sampled author names (queries_articles.jsonl, type author; the NAME is used, never a cluster or an
authors.author_id) collect candidate papers by loose blocking over ALL author_variants: transliterated family-name
Jaro-Winkler >= 0.85 against the name's family OR given part (both name orders), initial-only variants included.
Writes eval/judging/author_pool_rater1.csv and author_pool_rater2.csv:
  query_id, name, article_id, author_string_on_paper, title, year, journal, coauthors, same_person (yes/no/unsure)
Rows are shuffled per rater. Re-running keeps labels already typed (matched by query_id + name + article_id).
`cd backend && .venv/bin/python ../eval/author_pool.py`"""
import csv
import random
import re

from evalcommon import JUDGING, connect, load_queries

SEED = 12345
JW_MIN = 0.85
COLS = ["query_id", "name", "article_id", "author_string_on_paper", "title", "year", "journal", "coauthors", "same_person"]


def fam_translit(s: str) -> str:
    from app.authors import translit
    return re.sub(r"[^a-z]", "", translit(s))


def name_parts(name: str):
    """(family, given) of a sampled name written 'Family Given' (as the sampler stores it)."""
    toks = name.split()
    return toks[0], " ".join(toks[1:])


def matches(qfam: str, qgiven_first: str, vfam: str) -> bool:
    from app.authors import jaro_winkler
    v = fam_translit(vfam)
    return jaro_winkler(qfam, v) >= JW_MIN or (qgiven_first and jaro_winkler(qgiven_first, v) >= JW_MIN)


def read_labels(path):
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {(r["query_id"], r["name"], r["article_id"]): r["same_person"] for r in csv.DictReader(f) if r["same_person"].strip()}


def main():
    authors = [q for q in load_queries() if q["type"] == "author"]
    conn = connect()
    variants = conn.execute("SELECT variant_id, raw_name, family FROM author_variants").fetchall()
    fam_by_var = {v[0]: (v[1], v[2] or "") for v in variants}
    pool = {}  # (query_id, article_id) -> set of raw author strings
    for q in authors:
        fam, given = name_parts(q["name"])
        qf, qg = fam_translit(fam), fam_translit(given.split()[0]) if given else ""
        vids = [vid for vid, (raw, vf) in fam_by_var.items() if vf and matches(qf, qg, vf)]
        for vid, aid in conn.execute(
                """SELECT aa.variant_id, aa.article_id FROM article_authors aa JOIN articles a USING (article_id)
                   WHERE a.status = 'active' AND aa.variant_id = ANY(%s)""", (vids,)):
            pool.setdefault((q["id"], aid), set()).add(fam_by_var[vid][0])
    ids = sorted({a for _, a in pool})
    info = {}
    for aid, title, year, journal in conn.execute(
            """SELECT a.article_id, (SELECT t.text FROM article_texts t WHERE t.article_id = a.article_id AND t.field = 'title'
                                     ORDER BY (t.lang = 'en') DESC, t.lang LIMIT 1), a.year,
                      COALESCE((SELECT jt.title FROM journal_titles jt WHERE jt.journal_id = a.journal_id ORDER BY title_id LIMIT 1), a.source_key)
               FROM articles a WHERE a.article_id = ANY(%s)""", (ids,)):
        info[aid] = (title or "", year or "", journal or "")
    co = {}
    for aid, raw in conn.execute("SELECT aa.article_id, v.raw_name FROM article_authors aa JOIN author_variants v USING (variant_id) "
                                 "WHERE aa.article_id = ANY(%s) ORDER BY aa.article_id, aa.position", (ids,)):
        co.setdefault(aid, []).append(raw)
    names = {q["id"]: q["name"] for q in authors}
    keys = sorted(pool)
    JUDGING.mkdir(exist_ok=True)
    for i, rater in enumerate(("rater1", "rater2")):
        path = JUDGING / f"author_pool_{rater}.csv"
        old = read_labels(path)
        rows = [{"query_id": q, "name": names[q], "article_id": a, "author_string_on_paper": "; ".join(sorted(pool[(q, a)])),
                 "title": info[a][0][:200], "year": info[a][1], "journal": info[a][2][:80],
                 "coauthors": "; ".join(n for n in co.get(a, []) if n not in pool[(q, a)])[:250],
                 "same_person": old.get((q, names[q], str(a)), "")} for q, a in keys]
        random.Random(SEED + i).shuffle(rows)
        with path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLS)
            w.writeheader()
            w.writerows(rows)
    print(f"{len(keys)} (name, paper) candidates for {len(authors)} names; per name:",
          {q["id"]: sum(1 for k in keys if k[0] == q["id"]) for q in authors})


if __name__ == "__main__":
    main()
