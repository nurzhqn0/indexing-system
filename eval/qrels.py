"""S6: merge the two rater files into eval/qrels_topic.json and compute Cohen's kappa (unweighted and linear-weighted).
Disagreements are written to eval/judging/adjudicated.csv (columns: query_id, article_id, title_en, rater1, rater2, final);
fill `final` with 0/1/2 after the discussion and run this script again. Status is `complete` only when every pooled pair
has a final grade; otherwise `pending_judgements`. Pairs not in the pool count as 0 (standard pooling).
`cd backend && .venv/bin/python ../eval/qrels.py`"""
import csv
import json
import time

from evalcommon import HERE, JUDGING, label_source, sha256_file
from metrics import cohen_kappa, weighted_kappa

OUT = HERE / "qrels_topic.json"
GRADES = {"0", "1", "2"}


def read(path, col):
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {(r["query_id"], r["article_id"]): r for r in csv.DictReader(f)}


def merge(r1: dict, r2: dict, adj: dict):
    """Returns final {(q, a): grade}, disagreements [(q, a)], unlabelled [(q, a)]."""
    final, dis, missing = {}, [], []
    for k in sorted(set(r1) | set(r2)):
        a, b = r1.get(k, "").strip(), r2.get(k, "").strip()
        if a in GRADES and b in GRADES:
            if a == b:
                final[k] = int(a)
            else:
                dis.append(k)
                if adj.get(k, "").strip() in GRADES:
                    final[k] = int(adj[k])
        else:
            missing.append(k)
    return final, dis, missing


def main():
    rows1, rows2 = read(JUDGING / "pool_rater1.csv", "relevance"), read(JUDGING / "pool_rater2.csv", "relevance")
    r1 = {k: v["relevance"] for k, v in rows1.items()}
    r2 = {k: v["relevance"] for k, v in rows2.items()}
    adj_rows = read(JUDGING / "adjudicated.csv", "final")
    adj = {k: v["final"] for k, v in adj_rows.items()}
    final, dis, missing = merge(r1, r2, adj)
    both = [k for k in r1 if r1[k].strip() in GRADES and r2.get(k, "").strip() in GRADES]
    res = {"date": time.strftime("%Y-%m-%d"), "label_source": label_source(), "pairs": len(r1), "labelled_by_both": len(both), "disagreements": len(dis)}
    if both:
        x, y = [int(r1[k]) for k in both], [int(r2[k]) for k in both]
        res["cohen_kappa"] = round(cohen_kappa(x, y), 4)
        res["weighted_kappa_linear"] = round(weighted_kappa(x, y, [0, 1, 2]), 4)
    with (JUDGING / "adjudicated.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["query_id", "article_id", "title_en", "rater1", "rater2", "final"])
        for k in dis:
            w.writerow([k[0], k[1], rows1[k]["title_en"], r1[k], r2[k], adj.get(k, "")])
    unresolved = [k for k in dis if k not in final]
    res["status"] = "complete" if r1 and not missing and not unresolved else "pending_judgements"
    res["unlabelled_pairs"], res["unresolved_disagreements"] = len(missing), len(unresolved)
    qrels = {}
    for (q, a), g in final.items():
        qrels.setdefault(q, {})[a] = g
    res["qrels"] = qrels
    res["pool_index_sha256"] = sha256_file(JUDGING / "pool_index.json")
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: v for k, v in res.items() if k != "qrels"})


if __name__ == "__main__":
    main()
