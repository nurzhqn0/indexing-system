"""Pairwise precision/recall/F1 of the author clustering vs eval/authors_gold.json (S2).
Clusters in memory from the database (does not write to it). Baseline: merge only when the
cleaned name strings are identical. `cd backend && python ../eval/eval_authors.py`"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import psycopg  # noqa: E402

from app.authors import clean_name, cluster, load_overrides  # noqa: E402
from app.build_authors import DSN, load_inputs  # noqa: E402


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 4), "recall": round(r, 4),
            "f1": round(2 * p * r / (p + r), 4) if p + r else 0.0}


def score(gold, same_fn):
    tp = fp = fn = 0
    for g in gold:
        pred = same_fn(g["a_raw"], g["b_raw"])
        tp += pred and g["same"]
        fp += pred and not g["same"]
        fn += (not pred) and g["same"]
    return prf(tp, fp, fn)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold", default=str(ROOT / "eval" / "authors_gold.json"), help="labelled pairs JSON")
    args = ap.parse_args()
    gold = json.loads(Path(args.gold).read_text(encoding="utf-8"))
    with psycopg.connect(DSN) as conn:
        variants, aa, articles = load_inputs(conn)
    by_raw = {v["raw_name"]: v["variant_id"] for v in variants}
    gold = [g for g in gold if g["a_raw"] in by_raw and g["b_raw"] in by_raw]
    owner = {vid: i for i, c in enumerate(cluster(variants, aa, articles, load_overrides())) for vid in c["members"]}
    clean = {v["raw_name"]: clean_name(v["raw_name"]) for v in variants}
    res = {
        "date": date.today().isoformat(), "pairs": len(gold),
        "positives": sum(g["same"] for g in gold), "gold_file": str(Path(args.gold).name),
        "clustering": score(gold, lambda a, b: owner[by_raw[a]] == owner[by_raw[b]]),
        "baseline_exact_clean_name": score(gold, lambda a, b: clean[a] == clean[b]),
    }
    errors = []
    for g in gold:
        pred = owner[by_raw[g["a_raw"]]] == owner[by_raw[g["b_raw"]]]
        if pred != g["same"]:
            errors.append({**g, "predicted_same": pred})
    res["errors"] = errors
    tag = "" if Path(args.gold).name == "authors_gold.json" else "_" + Path(args.gold).stem
    out = ROOT / "eval" / "results" / f"{res['date']}_authors_eval{tag}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=2))
    print("written", out)


if __name__ == "__main__":
    main()
