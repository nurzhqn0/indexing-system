"""Rebuild `authors`, set author_variants.author_id, fill author_merge_candidates (S2).
`python -m app.build_authors`. Idempotent: same data in, same ids and counts out."""
import json
import os
from collections import Counter
from datetime import date

import psycopg

from app.authors import analyze, cluster_with_candidates, clean_name, display_names, family_tokens, load_overrides
from app.harvest.client import ROOT

DSN = os.environ.get("DATABASE_URL", "postgresql://registry:registry@localhost:5433/registry")
RESULTS_DIR = ROOT / "eval" / "results"


def load_inputs(conn):
    variants = [{"variant_id": v, "raw_name": r} for v, r in
                conn.execute("SELECT variant_id, raw_name FROM author_variants ORDER BY variant_id")]
    aa = conn.execute("""SELECT aa.article_id, aa.variant_id, aa.position FROM article_authors aa
                         JOIN articles a USING (article_id) WHERE a.status = 'active'
                         ORDER BY 1, 3""").fetchall()
    articles = dict(conn.execute("SELECT article_id, source_key FROM articles WHERE status = 'active'"))
    return variants, aa, articles


def build(conn, overrides=None) -> dict:
    variants, aa, articles = load_inputs(conn)
    clusters, candidates, stats = cluster_with_candidates(
        variants, aa, articles, load_overrides() if overrides is None else overrides)
    fams = family_tokens(clean_name(v["raw_name"]) for v in variants)
    info = {v["variant_id"]: analyze(v["raw_name"], fams) for v in variants}
    freq = Counter(vid for _, vid, _ in aa)

    conn.execute("UPDATE author_variants SET author_id = NULL")
    conn.execute("DELETE FROM author_merge_candidates")
    conn.execute("DELETE FROM authors")
    for vid, i in info.items():
        conn.execute("""UPDATE author_variants SET clean_name=%s, script=%s, family=%s, given=%s,
                        initials=%s, match_key=%s, family_key=%s, translit=%s WHERE variant_id=%s""",
                     (i["clean_name"], i["script"], i["family"], i["given"], i["initials"],
                      i["match_key"], i["family_key"], i["translit"], vid))
    for c in clusters:
        name, cyr = display_names(c["members"], info, freq)
        aid = min(c["members"])        # stable across rebuilds
        conn.execute("""INSERT INTO authors (author_id, display_name, latin_key, cyr_display)
                        VALUES (%s,%s,%s,%s)""", (aid, name, c["author_key"], cyr))
        conn.execute("UPDATE author_variants SET author_id=%s WHERE variant_id = ANY(%s)",
                     (aid, c["members"]))
    conn.execute("SELECT setval('authors_author_id_seq', GREATEST((SELECT COALESCE(max(author_id), 1) FROM authors), 1))")
    for a, b, reason in candidates:
        conn.execute("INSERT INTO author_merge_candidates (a_variant, b_variant, reason) VALUES (%s,%s,%s)",
                     (a, b, reason))
    biggest = sorted(clusters, key=lambda c: (-len(c["members"]), c["members"][0]))[:10]
    return {
        "date": date.today().isoformat(),
        "variants": len(variants),
        "authors": len(clusters),
        "merged_variants": len(variants) - len(clusters),
        "merge_pair_evidence": stats,
        "candidates": len(candidates),
        "candidates_by_reason": dict(Counter(r for _, _, r in candidates)),
        "largest_clusters": [{"author": display_names(c["members"], info, freq)[0],
                              "variants": [info[v]["clean_name"] for v in c["members"]]} for c in biggest],
    }


def main():
    with psycopg.connect(DSN) as conn:
        summary = build(conn)
        conn.commit()
        unassigned = conn.execute("SELECT count(*) FROM author_variants WHERE author_id IS NULL").fetchone()[0]
    summary["variants_without_author"] = unassigned
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / f"{summary['date']}_authors_build.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("written", out)


if __name__ == "__main__":
    main()
