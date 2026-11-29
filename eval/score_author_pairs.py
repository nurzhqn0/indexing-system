"""S6 / HA3 scoring on the human-labelled test pairs (eval/authors_test_pairs.csv).
Reads eval/judging/authors_rater_A.csv and _B.csv (same_person: yes/no/unsure), computes Cohen's kappa, writes the
disagreements to eval/judging/authors_adjudicated.csv (fill the `final` column with yes/no), and scores the CURRENT
clusterer (authors.author_id read now) and the exact-clean_name baseline: per stratum and stratum-weighted pairwise P/R/F1.
Nothing is filled automatically. `cd backend && .venv/bin/python ../eval/score_author_pairs.py`"""
import csv
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "eval"))

from evalcommon import label_source  # noqa: E402
from metrics import cohen_kappa, prf  # noqa: E402

HERE = ROOT / "eval"
J = HERE / "judging"
VALID = {"yes", "no", "unsure"}


def read_labels(path: Path) -> dict:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {r["pair_id"]: r["same_person"].strip().lower() for r in csv.DictReader(f)
                if r["same_person"].strip().lower() in VALID}


def read_adjudicated(path: Path) -> dict:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {r["pair_id"]: r["final"].strip().lower() for r in csv.DictReader(f)
                if r["final"].strip().lower() in ("yes", "no")}


def merge_labels(a: dict, b: dict, adj: dict) -> tuple[dict, list[str], list[str]]:
    """Final yes/no per pair. Returns (final, disagreements needing adjudication, still unresolved)."""
    final, disagree, unresolved = {}, [], []
    for pid in sorted(set(a) & set(b)):
        if a[pid] == b[pid] and a[pid] in ("yes", "no"):
            final[pid] = a[pid]
        else:
            disagree.append(pid)
            if pid in adj:
                final[pid] = adj[pid]
            else:
                unresolved.append(pid)
    return final, disagree, unresolved


def weighted_prf(rows: list[dict], strata: dict) -> dict:
    """rows: {stratum, truth: bool, pred: bool}. Each pair weighs population / (pairs actually scored in its stratum)."""
    tp = fp = fn = 0.0
    scored = {}
    for r in rows:
        scored[r["stratum"]] = scored.get(r["stratum"], 0) + 1
    for r in rows:
        s = strata[r["stratum"]]
        w = s["population"] / scored[r["stratum"]]
        tp += w * (r["pred"] and r["truth"])
        fp += w * (r["pred"] and not r["truth"])
        fn += w * ((not r["pred"]) and r["truth"])
    return prf(round(tp, 3), round(fp, 3), round(fn, 3))


def score(rows: list[dict], strata: dict) -> dict:
    per = {}
    for s in sorted(strata):
        sub = [r for r in rows if r["stratum"] == s]
        per[s] = {"n": len(sub), "positives": sum(r["truth"] for r in sub),
                  **prf(sum(r["pred"] and r["truth"] for r in sub), sum(r["pred"] and not r["truth"] for r in sub),
                        sum((not r["pred"]) and r["truth"] for r in sub))}
    return {"weighted": weighted_prf(rows, strata), "per_stratum": per}


def main():
    pairs = list(csv.DictReader((HERE / "authors_test_pairs.csv").open(encoding="utf-8", newline="")))
    strata_doc = json.loads((HERE / "authors_test_strata.json").read_text(encoding="utf-8"))
    la, lb = read_labels(J / "authors_rater_A.csv"), read_labels(J / "authors_rater_B.csv")
    adj = read_adjudicated(J / "authors_adjudicated.csv")
    out = {"date": time.strftime("%Y-%m-%d"), "label_source": label_source(), "pairs_file_sha256": hashlib.sha256((HERE / "authors_test_pairs.csv").read_bytes()).hexdigest(),
           "strata": strata_doc["strata"], "labelled_A": len(la), "labelled_B": len(lb)}
    both = sorted(set(la) & set(lb))
    if not both:
        out["pending"] = "pending_judgements"
        print(json.dumps(out, indent=1))
        return
    out["cohen_kappa_3class"] = round(cohen_kappa([la[p] for p in both], [lb[p] for p in both]), 4)
    yn = [p for p in both if la[p] != "unsure" and lb[p] != "unsure"]
    out["cohen_kappa_yes_no"] = round(cohen_kappa([la[p] for p in yn], [lb[p] for p in yn]), 4) if yn else None
    final, disagree, unresolved = merge_labels(la, lb, adj)
    out["n_both_labelled"], out["n_disagreements"], out["n_unresolved"] = len(both), len(disagree), len(unresolved)
    by_id = {p["pair_id"]: p for p in pairs}
    adj_path = J / "authors_adjudicated.csv"
    with adj_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pair_id", "name_a", "name_b", "rater_A", "rater_B", "final"])
        for pid in disagree:
            w.writerow([pid, by_id[pid]["name_a"], by_id[pid]["name_b"], la[pid], lb[pid], adj.get(pid, "")])
    if unresolved or len(both) < len(pairs):
        out["pending"] = "pending_adjudication_or_labels"
        out["note"] = (f"{len(pairs) - len(both)} pairs lack a label from both raters; {len(unresolved)} disagreements "
                       f"unresolved (fill `final` in {adj_path.name}). Scores below use resolved pairs only.")
    import psycopg
    from app.build_authors import DSN
    with psycopg.connect(DSN) as conn:
        info = {r[0]: (r[1], r[2]) for r in conn.execute("SELECT raw_name, author_id, clean_name FROM author_variants")}
    rows_c, rows_b = [], []
    for pid, truth in final.items():
        p = by_id[pid]
        a, b = info.get(p["name_a"]), info.get(p["name_b"])
        if not a or not b:
            continue
        base = {"stratum": p["stratum"], "truth": truth == "yes"}
        rows_c.append({**base, "pred": a[0] is not None and a[0] == b[0]})
        rows_b.append({**base, "pred": a[1] == b[1]})
    out["n_scored"] = len(rows_c)
    out["clusterer_current"] = score(rows_c, strata_doc["strata"])
    out["baseline_exact_clean_name"] = score(rows_b, strata_doc["strata"])
    out["ha3_pairwise"] = {"f1_weighted_clusterer": out["clusterer_current"]["weighted"]["f1"],
                           "f1_weighted_baseline": out["baseline_exact_clean_name"]["weighted"]["f1"],
                           "labels_source": "two LLM judges (ai_draft_llm), blind to system output; disagreements adjudicated by a team member" if not unresolved else "incomplete"}
    path = HERE / "results" / f"{out['date']}_authors_test_eval.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print("written", path)


if __name__ == "__main__":
    main()
