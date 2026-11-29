"""S6 / HA3: merge eval/judging/author_pool_rater{1,2}.csv into eval/qrels_author.json and compute Cohen's kappa.
Labels: yes / no / unsure. A pair is final when both raters agree on yes/no; every other pair (disagreement, unsure)
goes to eval/judging/author_pool_adjudicated.csv (query_id, article_id, name, author_string_on_paper, rater1, rater2, final;
fill `final` with yes/no) and this script is run again. Relevant papers for a query = final yes.
Status `complete` only when every pooled pair has a final label.
`cd backend && .venv/bin/python ../eval/qrels_author.py`"""
import csv
import json
import time

from evalcommon import HERE, JUDGING, label_source, sha256_file
from metrics import cohen_kappa

OUT = HERE / "qrels_author.json"
VALID = ("yes", "no")


def read(path):
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {(r["query_id"], r["article_id"]): r for r in csv.DictReader(f)}


def merge(l1: dict, l2: dict, adj: dict):
    """l1/l2: {(q, a): label}. Returns final {(q, a): yes/no}, needs-adjudication [(q, a)], unlabelled [(q, a)]."""
    final, need, missing = {}, [], []
    for k in sorted(set(l1) | set(l2)):
        a, b = l1.get(k, "").strip().lower(), l2.get(k, "").strip().lower()
        if a not in ("yes", "no", "unsure") or b not in ("yes", "no", "unsure"):
            missing.append(k)
        elif a == b and a in VALID:
            final[k] = a
        else:
            need.append(k)
            if adj.get(k, "").strip().lower() in VALID:
                final[k] = adj[k].strip().lower()
    return final, need, missing


def name_mismatches(rows: dict, names: dict) -> list:
    """query_ids whose CSV name differs from the name in queries_articles.jsonl (stale pool)."""
    return sorted({k[0] for k, r in rows.items() if r.get("name") != names.get(k[0])})


def main():
    from evalcommon import load_queries
    names = {q["id"]: q["name"] for q in load_queries() if q["type"] == "author"}
    r1, r2 = read(JUDGING / "author_pool_rater1.csv"), read(JUDGING / "author_pool_rater2.csv")
    adj_rows = read(JUDGING / "author_pool_adjudicated.csv")
    l1 = {k: v["same_person"] for k, v in r1.items()}
    l2 = {k: v["same_person"] for k, v in r2.items()}
    final, need, missing = merge(l1, l2, {k: v["final"] for k, v in adj_rows.items()})
    both = [k for k in l1 if l1[k].strip().lower() in ("yes", "no", "unsure") and l2.get(k, "").strip().lower() in ("yes", "no", "unsure")]
    res = {"date": time.strftime("%Y-%m-%d"), "label_source": label_source(), "pairs": len(l1), "labelled_by_both": len(both), "needs_adjudication": len(need)}
    if both:
        x, y = [l1[k].strip().lower() for k in both], [l2[k].strip().lower() for k in both]
        res["cohen_kappa_3class"] = round(cohen_kappa(x, y), 4)
        yn = [i for i in range(len(both)) if x[i] != "unsure" and y[i] != "unsure"]
        res["cohen_kappa_yes_no"] = round(cohen_kappa([x[i] for i in yn], [y[i] for i in yn]), 4) if yn else None
    with (JUDGING / "author_pool_adjudicated.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["query_id", "article_id", "name", "author_string_on_paper", "rater1", "rater2", "final"])
        for k in need:
            w.writerow([k[0], k[1], r1[k]["name"], r1[k]["author_string_on_paper"], l1[k], l2[k], adj_rows.get(k, {}).get("final", "")])
    unresolved = [k for k in need if k not in final]
    stale = sorted(set(name_mismatches(r1, names)) | set(name_mismatches(r2, names)))
    res["status"] = "complete" if r1 and not missing and not unresolved and not stale else "pending_judgements"
    if stale:
        res["stale_name_queries"] = stale
    res["unlabelled_pairs"], res["unresolved"] = len(missing), len(unresolved)
    qrels = {}
    for (q, a), lab in final.items():
        if lab == "yes":
            qrels.setdefault(q, []).append(int(a))
    res["queries_in_pool"] = sorted({k[0] for k in l1})
    res["qrels"] = {q: sorted(v) for q, v in qrels.items()}
    res["pool_sha256"] = [sha256_file(JUDGING / "author_pool_rater1.csv")]
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: v for k, v in res.items() if k != "qrels"})


if __name__ == "__main__":
    main()
