"""S6: article-search evaluation against the pre-registered hypotheses (eval/HYPOTHESES_articles.md, never edited here).

Judged queries: known-item, cross-lingual and typo (automatic qrels); topic (eval/qrels_topic.json, human pooled judging) and
author (eval/qrels_author.json, human pooled judging); a query without judgements is `pending`.
HA1 and HA2 are decided only when ALL 120 queries are judged ("all queries" in the pre-registration); until then they are
`pending: topic_qrels` (plus any other blocker) and every number below is interim, for description only. Holm is applied
over HA1-HA2 after both are decidable. M1-and / H-and are exploratory_posthoc: no Holm, no `supported`.
Output: eval/results/<YYYY-MM-DD_HHMM>_articles_eval.json (+ _articles_runs.json with every top-10 list).
`cd backend && .venv/bin/python ../eval/run_eval_articles.py`"""
import hashlib
import json
import platform
import random
import re
import subprocess
import time
from importlib.metadata import version

import numpy as np

from evalcommon import (HERE, JUDGING, QUERIES, RESULTS, connect, gemini_vector_count, load_queries, query_vectors,
                        label_source, repro_info, run_all_systems, sha256_file, stamp)
from metrics import holm, mrr_at_k, ndcg_at_k, paired_randomization, recall_at_k

SYSTEMS = ["B0", "M1", "M2", "M3e", "M3g", "H", "He", "Hg", "H4"]
EXPLORATORY = ["M1-and", "H-and"]
GEMINI_SYSTEMS = {"M3g", "H", "Hg", "H4", "H-and"}
SEED, PERMS = 12345, 10000
HYPOTHESES = HERE / "HYPOTHESES_articles.md"
QRELS_TOPIC = HERE / "qrels_topic.json"
QRELS_AUTHOR = HERE / "qrels_author.json"
RECALL_DEF = "Recall@k = |relevant ∩ top-k| / min(|relevant|, k)  (so the maximum is 1 when more than k papers are relevant)"
PRECISION_DEF = "P@10 = relevant in the returned top-10 / number returned (<= 10); unjudged returned papers count as not relevant"


# ---------------------------------------------------------------- pure helpers

def hypothesis_criteria(text: str) -> dict:
    """{id: {hypothesis, metric, supported_if}} parsed from the pre-registered table (text is copied, not retyped)."""
    out = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 4 and re.fullmatch(r"HA\d", cells[0]):
            out[cells[0]] = {"hypothesis": cells[1], "metric": cells[2], "supported_if": cells[3]}
    return out


def change_log_quotes(text: str, hid: str) -> list[str]:
    """Quote the change-log lines that amend `hid` (entry headings that mention it and numbered items that mention it)."""
    log = text.split("## Change log", 1)[-1].splitlines()
    out, heading = [], ""
    for line in log:
        if line.startswith("- 20"):
            heading = line.strip()
            if hid in line:
                out.append(heading)
        elif re.match(r"\s+\d+\.\s", line) and hid in line:
            out.append(f"{heading} :: {line.strip()}")
    return out


def decide_ha1(per_query: dict) -> dict:
    """H minus the best single method (M1, M3e, M3g) on nDCG@10 over all queries (arrays aligned by query)."""
    singles = {s: float(np.mean(per_query[s])) for s in ("M1", "M3e", "M3g")}
    best = max(singles, key=singles.get)
    t = paired_randomization(per_query["H"], per_query[best], PERMS, SEED)
    return {"best_single": best, "single_means": singles, "H_mean": float(np.mean(per_query["H"])),
            "diff": t["mean_diff"], "p_raw": t["p"], "test": t}


def decide_ha2(per_query: dict) -> dict:
    t = paired_randomization(per_query["M3g"], per_query["M3e"], PERMS, SEED)
    return {"diff": t["mean_diff"], "p_raw": t["p"], "test": t}


def finish_holm(ha1: dict, ha2: dict):
    adj = holm([ha1["p_raw"], ha2["p_raw"]])
    ha1["p_adjusted"], ha2["p_adjusted"] = adj
    ha1["supported"] = ha1["diff"] >= 0.03 and adj[0] < 0.05
    ha2["supported"] = ha2["diff"] > 0 and adj[1] < 0.05


def pending_reason(blockers: list[str]) -> dict:
    """The first blocker is the reported reason; the rest are listed under also_pending."""
    return {"pending": blockers[0], **({"also_pending": blockers[1:]} if len(blockers) > 1 else {})}


def author_script(q: str) -> str:
    return "cyrillic" if re.search(r"[Ѐ-ӿ]", q) else "latin"


def prec_at_k(ranked: list, relevant: set, k: int = 10) -> float:
    top = ranked[:k]
    return len(set(top) & relevant) / len(top) if top else 0.0


# ---------------------------------------------------------------- author systems (HA3 search part)

def author_papers(conn, ids):
    out = []
    for aid in ids:
        rows = conn.execute(
            """SELECT DISTINCT a.article_id, a.year FROM article_authors x JOIN author_variants v USING (variant_id)
               JOIN articles a USING (article_id) WHERE v.author_id = %s AND a.status = 'active'
               ORDER BY a.year DESC NULLS LAST, a.article_id""", (aid,)).fetchall()
        out += [r[0] for r in rows if r[0] not in out]
    return out


def unified_author_ranking(conn, q):
    """The /api/authors logic resolved at eval time (query_keys + DB), then each returned author's papers, newest first."""
    from app.routes_authors import _search_ids
    return author_papers(conn, _search_ids(conn, q, 20))


def ilike_author_ranking(conn, q):
    """Baseline: variants whose raw_name ILIKE-matches every query token; their papers by article id."""
    toks = re.findall(r"\w+", q)
    if not toks:
        return []
    cond = " AND ".join("v.raw_name ILIKE %s" for _ in toks)
    rows = conn.execute(
        f"""SELECT DISTINCT a.article_id FROM article_authors x JOIN author_variants v USING (variant_id)
            JOIN articles a USING (article_id) WHERE a.status = 'active' AND {cond} ORDER BY a.article_id""",
        [f"%{t}%" for t in toks]).fetchall()
    return [r[0] for r in rows]


def latest(pattern: str):
    files = sorted(RESULTS.glob(pattern), key=lambda p: p.stat().st_mtime)
    return files[-1] if files else None


# ---------------------------------------------------------------- latency

def hardware() -> dict:
    chip = None
    try:
        chip = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True, timeout=5).stdout.strip() or None
    except Exception:
        pass
    return {"machine": f"{platform.machine()} {platform.system()} {platform.python_version()}", "chip": chip}


def measure_latency(conn, queries, gemini_ok: bool, n: int = 20):
    """Warm, per-component timings on n seeded queries; a system's latency is the sum of its components per query."""
    from app import article_search as A
    from app import gemini
    from app.embed import encode
    from app.search import RRF_K, rrf
    sample = random.Random(SEED).sample(queries, n)
    encode("e5-small", ["warm up"], "query")
    failures = 0
    comp = {k: [] for k in ("e5_encode", "gemini_query", "b0", "fts", "trgm", "vec_e5", "vec_g", "rrf_H", "rrf_He", "rrf_Hg", "rrf_H4")}

    def timed(key, fn):
        t = time.perf_counter()
        r = fn()
        comp[key].append((time.perf_counter() - t) * 1000)
        return r
    for q in sample * 2:  # first pass warms caches; only the second pass is kept
        qt = q["q"]
        ev = timed("e5_encode", lambda: encode("e5-small", [qt], "query")[0])
        gv = timed("gemini_query", lambda: gemini.embed_query(qt)) if gemini_ok else None
        failures += gemini_ok and gv is None
        r = {"B0": timed("b0", lambda: A.b0(conn, qt)), "M1": timed("fts", lambda: A.fts(conn, qt)),
             "M2": timed("trgm", lambda: A.trgm(conn, qt)), "M3e": timed("vec_e5", lambda: A.vector(conn, ev, "article_emb_e5"))}
        r["M3g"] = timed("vec_g", lambda: A.vector(conn, gv, "article_emb_gemini", gemini.model_name())) if gemini_ok else []
        timed("rrf_He", lambda: rrf([r["M1"], r["M3e"]], RRF_K))
        if gemini_ok:
            timed("rrf_H", lambda: rrf([r["M1"], r["M3e"], r["M3g"]], RRF_K))
            timed("rrf_Hg", lambda: rrf([r["M1"], r["M3g"]], RRF_K))
            timed("rrf_H4", lambda: rrf([r["M1"], r["M2"], r["M3e"], r["M3g"]], RRF_K))
    # keep the second pass only
    for k in comp:
        comp[k] = comp[k][len(comp[k]) // 2:]
    need = {"B0": ["b0"], "M1": ["fts"], "M2": ["trgm"], "M3e": ["e5_encode", "vec_e5"], "He": ["e5_encode", "fts", "vec_e5", "rrf_He"],
            "M3g": ["gemini_query", "vec_g"], "H": ["e5_encode", "gemini_query", "fts", "vec_e5", "vec_g", "rrf_H"],
            "Hg": ["gemini_query", "fts", "vec_g", "rrf_Hg"],
            "H4": ["e5_encode", "gemini_query", "fts", "trgm", "vec_e5", "vec_g", "rrf_H4"]}
    out = {}
    for s in SYSTEMS:
        if s in GEMINI_SYSTEMS and not gemini_ok:
            out[s] = {"pending": "gemini_vectors_missing"}
            continue
        tot = np.sum([comp[c] for c in need[s]], axis=0)
        out[s] = {"p50_ms": round(float(np.percentile(tot, 50)), 1), "p95_ms": round(float(np.percentile(tot, 95)), 1)}
    return {**hardware(), "note": "warm (each query run once to warm up, second pass timed), in-process, 20 seeded queries from the eval set; "
            "includes query encoding (e5 on CPU) and the Gemini query call; excludes HTTP; hnsw.ef_search as in the code",
            "n": n, "gemini_query_failures": int(failures), "valid_for_paper": gemini_ok and failures == 0, "systems": out}


# ---------------------------------------------------------------- main

def main():
    queries = [q for q in load_queries() if not q.get("pending") and q["q"].strip()]
    all_queries = load_queries()
    conn = connect()
    n_articles = conn.execute("SELECT count(*), count(*) FILTER (WHERE status = 'active') FROM articles").fetchone()
    e5, g, gem_pending = query_vectors(conn, queries)
    pending = set(GEMINI_SYSTEMS) if g is None else set()
    runs = [run_all_systems(conn, q["q"], e5[i], g[i] if g else None) for i, q in enumerate(queries)]
    lang_of = {}
    for aid, l in conn.execute("SELECT article_id, lang FROM article_texts GROUP BY 1, 2"):
        lang_of.setdefault(aid, set()).add(l)

    qt = json.loads(QRELS_TOPIC.read_text(encoding="utf-8")) if QRELS_TOPIC.exists() else {"status": "pending_judgements"}
    qa = json.loads(QRELS_AUTHOR.read_text(encoding="utf-8")) if QRELS_AUTHOR.exists() else {"status": "pending_judgements"}
    topic_ready, author_ready = qt.get("status") == "complete", qa.get("status") == "complete"
    rels, xling = {}, {}
    for q in queries:
        if q["type"] == "topic":
            if not topic_ready:
                continue
            r = {int(a): g_ for a, g_ in qt["qrels"].get(q["id"], {}).items()}
            relevant = [a for a, g_ in r.items() if g_ > 0]
            xling[q["id"]] = bool(relevant) and all(q["lang"] not in lang_of.get(a, set()) for a in relevant)
        elif q["type"] == "author":
            if not author_ready or not qa["qrels"].get(q["id"]):
                continue
            r, xling[q["id"]] = {a: 1 for a in qa["qrels"][q["id"]]}, False
        else:
            r, xling[q["id"]] = {a: 1 for a in q["targets"]}, q["cross_lingual"]
        rels[q["id"]] = r
    judged = [i for i, q in enumerate(queries) if q["id"] in rels]
    blockers = []
    if not topic_ready:
        blockers.append("topic_qrels")
    if not author_ready:
        blockers.append("author_qrels")
    if any(q.get("pending") for q in all_queries):
        blockers.append("cyrillic_author_queries_by_team")
    if g is None:
        blockers.append("gemini_vectors_missing")
    if len(judged) != len(all_queries):  # e.g. an author query with an empty relevant set: HA1/HA2 are decided on all 120 queries only
        blockers.append("unjudged_queries")
    complete_all = not blockers
    status = "complete" if complete_all else "interim_not_for_hypothesis_decisions"

    ALL = SYSTEMS + EXPLORATORY
    per_q = {}
    for s in ALL:
        if s in pending:
            continue
        m = {"ndcg10": [], "mrr10": [], "recall10": [], "recall1": []}
        for i in judged:
            ranked = [a for a, _ in runs[i][s]]
            r = rels[queries[i]["id"]]
            relevant = {a for a, g_ in r.items() if g_ > 0}
            m["ndcg10"].append(ndcg_at_k(ranked, r, 10))
            m["mrr10"].append(mrr_at_k(ranked, relevant, 10))
            m["recall10"].append(recall_at_k(ranked, relevant, 10))
            m["recall1"].append(recall_at_k(ranked, relevant, 1))
        per_q[s] = m

    def summary(idx, systems):
        out = {}
        for s in systems:
            if s in pending:
                out[s] = {"pending": gem_pending}
                continue
            out[s] = {"n": len(idx)}
            for key, name in (("ndcg10", "nDCG@10"), ("mrr10", "MRR@10"), ("recall10", "Recall@10"), ("recall1", "Recall@1")):
                out[s][name] = round(float(np.mean([per_q[s][key][j] for j in idx])), 4) if idx else None
        return out

    types_in = lambda idx: sorted({queries[judged[j]]["type"] for j in idx})  # noqa: E731
    allj = list(range(len(judged)))
    res = {"status": status, "recall_definition": RECALL_DEF,
           "ndcg_definition": "nDCG@10 with graded gain 2^rel - 1 (binary 0/1 for known-item/typo/author qrels), unjudged = 0",
           "blockers": blockers,
           "overall": {"scope": f"all judged queries ({len(judged)} of {len(all_queries)}); types: {types_in(allj)}",
                       "n_queries": len(allj), **summary(allj, SYSTEMS)}}
    res["by_type"], res["by_lang"] = {}, {}
    for t in sorted({q["type"] for q in all_queries}):
        idx = [j for j, i in enumerate(judged) if queries[i]["type"] == t]
        res["by_type"][t] = {"scope": f"type {t}", **summary(idx, SYSTEMS)} if idx else {
            "pending": {"topic": "topic_qrels", "author": "author_qrels"}.get(t, "no_queries"),
            "n_queries_in_set": sum(q["type"] == t for q in all_queries)}
    for l in sorted({q["lang"] for q in all_queries if q["type"] != "author"}):  # author queries: see HA3 (script split)
        idx = [j for j, i in enumerate(judged) if queries[i]["lang"] == l and queries[i]["type"] != "author"]
        res["by_lang"][l] = {"scope": f"query language {l}, author queries excluded; judged types: {types_in(idx)}", "n_queries": len(idx), **summary(idx, SYSTEMS)}
    xidx = [j for j, i in enumerate(judged) if xling[queries[i]["id"]]]
    res["cross_lingual"] = {"scope": f"cross-lingual subset of judged queries; types: {types_in(xidx)}"
                                      + ("" if topic_ready else " (topic queries not yet judged, so none are included)"),
                            "definition": "query language not among the text languages of the (relevant) articles",
                            "n_queries": len(xidx), **summary(xidx, SYSTEMS)}
    res["exploratory_posthoc"] = {
        "label": "exploratory_posthoc", "note": "M1-and requires every query token (AND). Specified in the change log before any H/M3g number; "
        "no Holm, no hypothesis decision; never replaces the primary M1/H.",
        "overall": {"scope": res["overall"]["scope"], **summary(allj, EXPLORATORY)},
        "by_type": {t: summary([j for j, i in enumerate(judged) if queries[i]["type"] == t], EXPLORATORY)
                    for t in sorted({queries[i]["type"] for i in judged})},
        "cross_lingual": summary(xidx, EXPLORATORY)}

    # HA1 / HA2
    text = HYPOTHESES.read_text(encoding="utf-8")
    ha1, ha2 = {"scope": "all 120 queries"}, {"scope": "cross-lingual subset of all 120 queries"}
    if not complete_all:
        ha1.update(pending_reason(blockers))
        ha2.update(pending_reason(blockers))
    else:
        ndcg = {s: per_q[s]["ndcg10"] for s in per_q}
        ha1.update(decide_ha1(ndcg))
        ha2.update(decide_ha2({s: [per_q[s]["ndcg10"][j] for j in xidx] for s in per_q}) if xidx else {"pending": "no_cross_lingual_queries"})
        if "pending" not in ha2:
            finish_holm(ha1, ha2)

    # HA3: author search (human pooled qrels) + pairwise F1 (human-labelled pairs)
    aq = [i for i, q in enumerate(queries) if q["type"] == "author"]
    ha3 = {"search_recall_definition": RECALL_DEF, "search_precision_definition": PRECISION_DEF, "queries_status": "ai_draft (Latin and Cyrillic; Cyrillic by gemini-pro-latest)",
           "amended_by": change_log_quotes(text, "HA3")}
    split = {}
    for script in ("latin", "cyrillic"):
        idx = [i for i in aq if author_script(queries[i]["q"]) == script and queries[i]["id"] in rels]
        n_all = sum(1 for q in all_queries if q["type"] == "author" and (author_script(q["q"]) == script if q["q"].strip() else script == "cyrillic"))
        if not idx or not author_ready:
            split[script] = {"pending": "author_qrels" if not author_ready else "cyrillic_author_queries_by_team", "n_queries_in_set": n_all}
            continue
        row = {"n_queries": len(idx), "n_queries_in_set": n_all}
        for name, fn in (("unified", unified_author_ranking), ("raw_ilike_baseline", ilike_author_ranking)):
            ranks = [fn(conn, queries[i]["q"]) for i in idx]
            rel = [{a for a, g_ in rels[queries[i]["id"]].items() if g_ > 0} for i in idx]
            row[name] = {"P@10": round(float(np.mean([prec_at_k(r, x) for r, x in zip(ranks, rel)])), 4),
                         "Recall@10": round(float(np.mean([recall_at_k(r, x, 10) for r, x in zip(ranks, rel)])), 4)}
            row[f"_{name}_recall_list"] = [recall_at_k(r, x, 10) for r, x in zip(ranks, rel)]
        split[script] = row
    done = [v for v in split.values() if "pending" not in v]
    ha3["search_by_script"] = {k: {kk: vv for kk, vv in v.items() if not kk.startswith("_")} for k, v in split.items()}
    if len(done) == 2:
        u = [x for v in done for x in v["_unified_recall_list"]]
        b = [x for v in done for x in v["_raw_ilike_baseline_recall_list"]]
        ha3["recall10_unified"], ha3["recall10_ilike_baseline"] = round(float(np.mean(u)), 4), round(float(np.mean(b)), 4)
        ha3["recall_test"] = paired_randomization(u, b, PERMS, SEED)
    else:
        ha3["recall10"] = {"pending": "author_qrels_or_cyrillic_queries"}
    af = latest("*_authors_test_eval.json")
    test = json.loads(af.read_text(encoding="utf-8")) if af else None
    if test and "ha3_pairwise" in test and "pending" not in test:
        ha3["pairwise"] = {"source": af.name, **test["ha3_pairwise"]}
    else:
        ha3["pairwise"] = {"pending": "pending_author_pair_labels"}
    if "recall10_unified" in ha3 and "source" in ha3["pairwise"]:
        f1, base = ha3["pairwise"]["f1_weighted_clusterer"], ha3["pairwise"]["f1_weighted_baseline"]
        ha3["supported"] = bool(f1 >= 0.90 and f1 > base and ha3["recall10_unified"] > ha3["recall10_ilike_baseline"])
    else:
        ha3["supported"] = None
    dev = latest("*_authors_eval.json")
    if dev:
        d = json.loads(dev.read_text(encoding="utf-8"))
        ha3["dev_set_descriptive_only"] = {"source": dev.name, "clusterer_f1": d["clustering"]["f1"], "baseline_f1": d["baseline_exact_clean_name"]["f1"],
                                           "note": "authors_gold.json is the development set and is not used for HA3"}
    # HA4
    rf = latest("*_rag_eval.json")
    ha4 = (json.loads(rf.read_text(encoding="utf-8")).get("ha4") if rf else None) or {"pending": "pending_rag_ratings"}

    crit = hypothesis_criteria(text)
    hyp = {}
    for hid, body in (("HA1", ha1), ("HA2", ha2), ("HA3", ha3), ("HA4", ha4)):
        body = dict(body)
        body.setdefault("supported", None)
        entry = {**crit[hid], "criterion_source": "eval/HYPOTHESES_articles.md", **body,
                 "status": "pending" if body["supported"] is None else "decided",
                 "provisional": True, "provisional_reason": "queries are ai_draft until the team reviews them"}
        entry.setdefault("amended_by", change_log_quotes(text, hid))
        hyp[hid] = entry
    res["hypotheses"] = hyp

    res["latency"] = measure_latency(conn, queries, g is not None)
    res["meta"] = {
        "date": time.strftime("%Y-%m-%d %H:%M"), "queries_sha256": sha256_file(QUERIES), "n_queries": len(all_queries),
        "n_queries_judged": len(judged), "qrels_topic_sha256": sha256_file(QRELS_TOPIC), "topic_status": qt.get("status"),
        "qrels_author_sha256": sha256_file(QRELS_AUTHOR), "author_status": qa.get("status"),
        "automatic_qrels_sha256": hashlib.sha256(json.dumps({q["id"]: q["targets"] for q in all_queries if q["type"] not in ("topic", "author")}, sort_keys=True).encode()).hexdigest(),
        "pool_index_sha256": sha256_file(JUDGING / "pool_index.json"),
        "articles_in_db": n_articles[0], "articles_active": n_articles[1], "gemini_vectors": gemini_vector_count(conn),
        "gemini_vectors_pending": gem_pending, "pending_systems": sorted(pending),
        "seed": SEED, "permutations": PERMS, "source_of_queries": "ai_draft (the Cyrillic author queries are an AI substitute, gemini-pro-latest, see judging/llm_judges_meta.json)",
        "label_source": label_source(),
        **repro_info(),
        "versions": {p: version(p) for p in ("numpy", "psycopg", "sentence-transformers", "pgvector")}}
    tag = stamp()
    out = RESULTS / f"{tag}_articles_eval.json"
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    (RESULTS / f"{tag}_articles_runs.json").write_text(json.dumps(
        {q["id"]: {s: [a for a, _ in runs[i][s][:10]] for s in ALL if s not in pending} for i, q in enumerate(queries)}), encoding="utf-8")
    print("wrote", out, "| status:", status, "| blockers:", blockers)
    print(json.dumps({"overall": res["overall"], "cross_lingual": res["cross_lingual"], "by_type": res["by_type"],
                      "exploratory": res["exploratory_posthoc"]["overall"], "latency": res["latency"]["systems"]}, indent=1))
    for h, b in hyp.items():
        print(h, b["status"], {k: v for k, v in b.items() if k in ("pending", "also_pending", "supported", "diff", "p_adjusted")})


if __name__ == "__main__":
    main()
