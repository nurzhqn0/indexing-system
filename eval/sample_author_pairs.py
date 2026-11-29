"""S6 / HA3: blind test pairs for the author-unification hypothesis (see the change log in HYPOTHESES_articles.md).
The sample is drawn WITHOUT the clusterer: only author_variants (raw/clean name, family, given, family_key, script)
and article_authors/articles for context. authors.author_id is never read here (it is read at scoring time only).
Loose blocking over all variants: family-part Jaro-Winkler >= 0.85 OR trigram similarity >= 0.5 on transliterated family names.
Strata (disjoint, assigned in this order): iv cross-script, i same family_key + two different full given names,
ii same family_key + initial vs full, iii different family_key, v rest of the blocked pool. Seed 12345.
Writes eval/authors_test_pairs.csv (with stratum), eval/authors_test_strata.json (population sizes),
eval/judging/authors_rater_A.csv and authors_rater_B.csv (no stratum, shuffled). Labels (same_person yes/no/unsure) stay empty.
`cd backend && .venv/bin/python ../eval/sample_author_pairs.py`"""
import csv
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

HERE = ROOT / "eval"
SEED = 12345
QUOTAS = {"i": 40, "ii": 30, "iii": 30, "iv": 20, "v": 30}
JW_MIN, TRGM_MIN = 0.85, 0.5
COLS_SIDE = [f"{s}_{k}{i}" for s in ("a", "b") for i in (1, 2) for k in ("title", "year", "journal", "coauthors")]
COLS = ["pair_id", "stratum", "name_a", "name_b"] + COLS_SIDE + ["same_person"]


def trigrams(s: str) -> set:
    """pg_trgm-style trigram set of one word (padded with two leading and one trailing blank)."""
    s = f"  {s} "
    return {s[i:i + 3] for i in range(len(s) - 2)}


def trgm_sim(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else 0.0


def is_initial_given(given: str) -> bool:
    toks = [t for t in re.split(r"[\s.\-]+", given) if t]
    return bool(toks) and all(len(t) <= 2 for t in toks)


def is_full_given(given: str) -> bool:
    toks = [t for t in re.split(r"[\s.\-]+", given) if t]
    return bool(toks) and len(toks[0]) >= 3


def stratum_of(a: dict, b: dict) -> str:
    if (a["script"] == "cyrillic") != (b["script"] == "cyrillic"):
        return "iv"
    if a["family_key"] == b["family_key"]:
        if is_full_given(a["given"]) and is_full_given(b["given"]) and a["given"].lower() != b["given"].lower():
            return "i"
        if is_initial_given(a["given"]) != is_initial_given(b["given"]) and (
                is_full_given(a["given"]) or is_full_given(b["given"])):
            return "ii"
        return "v"
    return "iii"


def blocked_pairs(variants: list[dict]) -> list[tuple[int, int]]:
    """Index pairs (i < j) of variants whose transliterated family names are loosely similar."""
    from app.authors import jaro_winkler, translit
    fams = {}
    for i, v in enumerate(variants):
        f = re.sub(r"[^a-z]", "", translit(v["family"]))
        fams.setdefault(f, []).append(i)
    keys = sorted(fams)
    tg = {k: trigrams(k) for k in keys}
    out = []
    for x, ka in enumerate(keys):
        for kb in keys[x:]:
            if ka == kb:
                ok = True
            elif abs(len(ka) - len(kb)) > max(len(ka), len(kb)) * 0.5:
                ok = False
            else:
                ok = jaro_winkler(ka, kb) >= JW_MIN or trgm_sim(tg[ka], tg[kb]) >= TRGM_MIN
            if not ok:
                continue
            for i in fams[ka]:
                for j in fams[kb]:
                    if i < j or (ka != kb and i != j):
                        out.append((min(i, j), max(i, j)))
    return sorted(set(out))


def load(conn):
    variants = [{"variant_id": r[0], "raw": r[1], "clean": r[2], "script": r[3], "family": r[4] or "",
                 "given": r[5] or "", "family_key": r[6] or ""}
                for r in conn.execute("""SELECT variant_id, raw_name, clean_name, script, family, given, family_key
                                         FROM author_variants ORDER BY variant_id""")]
    ctx = {}
    for vid, aid, title, year, journal in conn.execute(
            """SELECT aa.variant_id, a.article_id,
                      (SELECT t.text FROM article_texts t WHERE t.article_id = a.article_id AND t.field = 'title'
                       ORDER BY (t.lang = 'en') DESC, t.lang LIMIT 1), a.year,
                      COALESCE((SELECT jt.title FROM journal_titles jt WHERE jt.journal_id = a.journal_id
                                ORDER BY title_id LIMIT 1), a.source_key)
               FROM article_authors aa JOIN articles a USING (article_id) ORDER BY aa.variant_id, a.year DESC NULLS LAST, a.article_id"""):
        ctx.setdefault(vid, []).append((aid, title, year, journal))
    co = {}
    for aid, vid, name in conn.execute(
            "SELECT aa.article_id, aa.variant_id, v.clean_name FROM article_authors aa JOIN author_variants v USING (variant_id)"):
        co.setdefault(aid, []).append((vid, name))
    return variants, ctx, co


def side_cells(v, ctx, co):
    cells = {}
    papers = ctx.get(v["variant_id"], [])[:2]
    for i in (1, 2):
        p = papers[i - 1] if i <= len(papers) else None
        cells[f"title{i}"] = (p[1] or "")[:160] if p else ""
        cells[f"year{i}"] = p[2] if p and p[2] else ""
        cells[f"journal{i}"] = (p[3] or "")[:80] if p else ""
        cells[f"coauthors{i}"] = "; ".join(n for vid, n in co.get(p[0], []) if vid != v["variant_id"])[:200] if p else ""
    return cells


def build(variants, ctx, co):
    rng = random.Random(SEED)
    pool = blocked_pairs(variants)
    by = {k: [] for k in QUOTAS}
    for i, j in pool:
        by[stratum_of(variants[i], variants[j])].append((i, j))
    strata, chosen = {}, []
    for k, quota in QUOTAS.items():
        cand = by[k]
        pick = rng.sample(cand, min(quota, len(cand)))
        strata[k] = {"population": len(cand), "sampled": len(pick)}
        chosen += [(k, i, j) for i, j in sorted(pick)]
    rows = []
    for n, (k, i, j) in enumerate(chosen, 1):
        a, b = variants[i], variants[j]
        if rng.random() < 0.5:
            a, b = b, a
        row = {"pair_id": f"ap-{n:03d}", "stratum": k, "name_a": a["raw"], "name_b": b["raw"], "same_person": ""}
        for side, v in (("a", a), ("b", b)):
            row.update({f"{side}_{c}": val for c, val in side_cells(v, ctx, co).items()})
        rows.append(row)
    return rows, strata, len(pool)


def write_csv(path, rows, cols):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main():
    import psycopg
    from app.build_authors import DSN
    with psycopg.connect(DSN) as conn:
        variants, ctx, co = load(conn)
    rows, strata, pool_n = build(variants, ctx, co)
    write_csv(HERE / "authors_test_pairs.csv", rows, COLS)
    (HERE / "authors_test_strata.json").write_text(json.dumps(
        {"seed": SEED, "variants": len(variants), "blocked_pool": pool_n, "blocking": f"JW>={JW_MIN} or trigram>={TRGM_MIN} on translit family",
         "strata": strata}, indent=1), encoding="utf-8")
    blind = [c for c in COLS if c != "stratum"]
    for name, seed in (("A", SEED), ("B", SEED + 1)):
        shuffled = rows[:]
        random.Random(seed).shuffle(shuffled)
        write_csv(HERE / "judging" / f"authors_rater_{name}.csv", shuffled, blind)
    print(f"{len(rows)} pairs; strata {strata}; pool {pool_n}")


if __name__ == "__main__":
    main()
