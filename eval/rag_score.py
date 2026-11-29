"""S6 / HA4: score the filled RAG rater CSVs (eval/judging/rag_rater1.csv, rag_rater2.csv) against the latest
eval/results/*_rag_answers.json. Output eval/results/<date>_rag_eval.json.
  citation precision = share of cited papers a rater marked in `cited_relevant`, over ALL ok answers that cite >= 1 paper
                       (out-of-corpus questions included; HA4 uses this), averaged over the two raters; the answerable-only
                       figure is reported as a secondary number;
  invalid-citation rate = invalid [n] markers / (invalid [n] markers + distinct valid cited papers), from the S5 post-check,
                       over all ok answers (a repeated valid marker counts once, an invalid marker counts every time);
  faithfulness / usefulness = median over both raters' ratings; Cohen's weighted kappa (linear) between raters.
HA4 text is copied from HYPOTHESES_articles.md. Pending unless all questions have an answer (an LLM failure counts as a failure,
not as a skipped question), no answer is degraded (retrieval fell back), both CSVs are filled, and the CSVs belong to the answers
file used (rag_rater_meta.json sha256) and cover exactly the answered question set.
`cd backend && .venv/bin/python ../eval/rag_score.py`"""
import csv
import json
import re
import statistics
import time

from evalcommon import JUDGING, RESULTS, label_source, sha256_file, stamp
from metrics import weighted_kappa
from run_eval_articles import HYPOTHESES, hypothesis_criteria


def read_rater(path):
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {r["question_id"]: r for r in csv.DictReader(f)}


def parse_list(s: str) -> set:
    return {int(x) for x in re.findall(r"\d+", s or "")}


def rating(s):
    s = (s or "").strip()
    return int(s) if s.isdigit() and 1 <= int(s) <= 5 else None


def invalid_rate(answers: dict) -> dict:
    ok = [a for a in answers.values() if a.get("status") == "ok"]
    inv = sum(len(a["invalid_citations"]) for a in ok)
    valid = sum(len(a["citations"]) for a in ok)
    return {"invalid_markers": inv, "distinct_valid_citations": valid, "rate": round(inv / (inv + valid), 4) if inv + valid else 0.0}


def citation_precision(answers, questions, rater_rows, answerable_only=False):
    """Micro precision for one rater over all ok answers with >= 1 cited paper (optionally answerable questions only).
    Iterates over the answers: a cited answer with no row from the rater is an error, not a skip."""
    cited = rel = 0
    for qid, a in answers.items():
        if a.get("status") != "ok" or not a["citations"] or (answerable_only and not questions[qid]["answerable"]):
            continue
        if qid not in rater_rows:
            raise ValueError(f"rater has no row for answered question {qid}")
        row = rater_rows[qid]
        ns = {c["n"] for c in a["citations"]}
        cited += len(ns)
        if not (row.get("cited_relevant") or "").strip():
            raise ValueError(f"rater left cited_relevant empty for {qid}, which cites papers (write 0 or none if none are relevant)")
        rel += len(ns & parse_list(row.get("cited_relevant")))
    return (rel / cited if cited else None), cited


def squash(s) -> str:
    """Whitespace-normalised text (CSV/Excel may change newlines and spacing)."""
    return " ".join((s or "").split())


def rater_problem(meta, answers_name, answers_sha, answered_ids, r1, r2, answers=None):
    """None if both rater CSVs were made from this answers file and cover exactly the answered questions, else a message.
    With `answers`, each CSV answer cell must equal the answer text (whitespace-normalised) and an answer that cites
    papers needs a non-empty cited_relevant cell (explicit 0 / none = none relevant)."""
    if not meta or meta.get("answers_sha256") != answers_sha:
        return f"rater CSVs were not made from {answers_name} (rag_rater_meta.json missing or sha256 differs)"
    for name, rows in (("rater1", r1), ("rater2", r2)):
        if set(rows) != set(answered_ids):
            return f"{name} CSV question set differs from the answered set (missing {sorted(set(answered_ids) - set(rows))}, extra {sorted(set(rows) - set(answered_ids))})"
        for qid, a in (answers or {}).items():
            if qid not in rows:
                continue
            if squash(rows[qid].get("answer")) != squash(a.get("answer")):
                return f"{name} CSV answer text for {qid} differs from the answers file"
            if a.get("citations") and not (rows[qid].get("cited_relevant") or "").strip():
                return f"{name} CSV has an empty cited_relevant for {qid}, which cites papers (write 0 or none if none are relevant)"
    return None


FAILURE_RULES = ("Rule-based, descriptive only, computed from the answers file and the two raters' CSV labels; a question can fall into several categories. "
                 "ooc_declined_with_closest_citations: answerable is false, not_covered is true and the answer cites at least one paper. "
                 "ooc_answered_as_if_covered: answerable is false and not_covered is false. "
                 "answerable_declined: answerable is true and not_covered is true. "
                 "answerable_unsupported_citation: answerable is true and at least one cited paper is in neither rater's cited_relevant list "
                 "(the looser count, answerable_unsupported_citation_any_judge, needs only one rater to have left a cited paper unmarked). "
                 "low_faithfulness: mean of the two raters' faithfulness ratings < 4. low_usefulness: mean of the two usefulness ratings < 4. "
                 "judges_disagree_usefulness: absolute difference of the two usefulness ratings >= 2. Only answers with status ok are classified.")


def failure_types(answers, questions, r1, r2) -> dict:
    """Deterministic sort of ok answers into descriptive failure categories (see FAILURE_RULES). No thresholds or HA4 logic."""
    cats = {k: [] for k in ("ooc_declined_with_closest_citations", "ooc_answered_as_if_covered", "answerable_declined",
                            "answerable_unsupported_citation", "answerable_unsupported_citation_any_judge",
                            "low_faithfulness", "low_usefulness", "judges_disagree_usefulness")}
    for qid in sorted(answers):
        a = answers[qid]
        if a.get("status") != "ok":
            continue
        ans, nc = questions[qid]["answerable"], bool(a.get("not_covered"))
        if not ans and nc and a.get("citations"):
            cats["ooc_declined_with_closest_citations"].append(qid)
        if not ans and not nc:
            cats["ooc_answered_as_if_covered"].append(qid)
        if ans and nc:
            cats["answerable_declined"].append(qid)
        a1, a2 = r1[qid], r2[qid]
        if ans:
            ns = {c["n"] for c in a.get("citations", [])}
            rel1, rel2 = parse_list(a1.get("cited_relevant")), parse_list(a2.get("cited_relevant"))
            if ns - (rel1 | rel2):
                cats["answerable_unsupported_citation"].append(qid)
            if ns - (rel1 & rel2):
                cats["answerable_unsupported_citation_any_judge"].append(qid)
        f, u = [rating(r[qid]["faithfulness_1to5"]) for r in (r1, r2)], [rating(r[qid]["usefulness_1to5"]) for r in (r1, r2)]
        if all(f) and sum(f) / 2 < 4:
            cats["low_faithfulness"].append(qid)
        if all(u) and sum(u) / 2 < 4:
            cats["low_usefulness"].append(qid)
        if all(u) and abs(u[0] - u[1]) >= 2:
            cats["judges_disagree_usefulness"].append(qid)
    return {"rules": FAILURE_RULES, "n_classified": sum(a.get("status") == "ok" for a in answers.values()),
            **{k: {"count": len(v), "question_ids": v} for k, v in cats.items()}}


def main():
    out = {"date": time.strftime("%Y-%m-%d"), "label_source": label_source()}
    files = sorted(RESULTS.glob("*_rag_answers.json"))
    crit = hypothesis_criteria(HYPOTHESES.read_text(encoding="utf-8"))["HA4"]
    path = RESULTS / f"{stamp()}_rag_eval.json"
    if not files or json.loads(files[-1].read_text(encoding="utf-8"))["status"] == "pending_llm":
        out["ha4"] = {**crit, "pending": "pending_llm", "supported": None}
    else:
        doc = json.loads(files[-1].read_text(encoding="utf-8"))
        answers, questions = doc["answers"], doc["questions"]
        out["answers_file"], out["answers_sha256"] = files[-1].name, sha256_file(files[-1])
        out["n_questions"], out["n_answered"], out["n_failed"] = doc["n_questions"], doc["n_answered"], doc.get("n_failed", doc["n_questions"] - doc["n_answered"])
        out["n_degraded"], out["n_truncated"], out["rag_meta"] = doc.get("n_degraded"), doc.get("n_truncated"), doc.get("meta")
        r1, r2 = read_rater(JUDGING / "rag_rater1.csv"), read_rater(JUDGING / "rag_rater2.csv")
        out["invalid_citations"] = invalid_rate(answers)
        nc = {k: [a["not_covered"] for i, a in answers.items() if a.get("status") == "ok" and (questions[i]["answerable"] == k)]
              for k in (True, False)}
        out["not_covered_rate_descriptive"] = {"answerable": round(sum(nc[True]) / len(nc[True]), 4) if nc[True] else None,
                                               "out_of_corpus": round(sum(nc[False]) / len(nc[False]), 4) if nc[False] else None}
        filled = [rows for rows in (r1, r2) if rows and all(rating(r["faithfulness_1to5"]) for r in rows.values())]
        meta_path = JUDGING / "rag_rater_meta.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else None
        ok_ids = [i for i, a in answers.items() if a.get("status") == "ok"]
        problem = rater_problem(meta, files[-1].name, out["answers_sha256"], ok_ids, r1, r2, {i: answers[i] for i in ok_ids}) if len(filled) == 2 else None
        if doc["n_answered"] < doc["n_questions"]:
            out["ha4"] = {**crit, "pending": "incomplete_answers", "supported": None,
                          "note": f"{out['n_failed']} of {doc['n_questions']} questions have no answer; an LLM failure counts as a failure, HA4 is not decided on a subset"}
        elif doc.get("n_degraded"):
            out["ha4"] = {**crit, "pending": "degraded_answers", "supported": None,
                          "note": f"{doc['n_degraded']} answers were produced from degraded retrieval; re-run rag_eval.py before deciding HA4"}
        elif len(filled) < 2:
            out["ha4"] = {**crit, "pending": "pending_rater_labels", "supported": None, "invalid_citation_rate": out["invalid_citations"]["rate"]}
        elif problem:
            out["ha4"] = {**crit, "pending": "rater_files_mismatch", "supported": None, "note": problem}
        else:
            prec = [citation_precision(answers, questions, r) for r in (r1, r2)]
            prec_a = [citation_precision(answers, questions, r, True) for r in (r1, r2)]
            out["citation_precision_answerable_only_secondary"] = {"per_rater": [p for p, _ in prec_a]}
            common = sorted(set(r1) & set(r2))
            f1_, f2_ = [rating(r1[q]["faithfulness_1to5"]) for q in common], [rating(r2[q]["faithfulness_1to5"]) for q in common]
            u1_, u2_ = [rating(r1[q]["usefulness_1to5"]) for q in common], [rating(r2[q]["usefulness_1to5"]) for q in common]
            cp = [p for p, _ in prec if p is not None]
            out["citation_precision"] = {"per_rater": [p for p, _ in prec], "cited_papers": [n for _, n in prec],
                                         "mean": round(sum(cp) / len(cp), 4) if cp else None}
            out["median_faithfulness"] = statistics.median(f1_ + f2_)
            out["median_usefulness"] = statistics.median([x for x in u1_ + u2_ if x])
            out["weighted_kappa_faithfulness"] = round(weighted_kappa(f1_, f2_, [1, 2, 3, 4, 5]), 4)
            if all(u1_) and all(u2_):
                out["weighted_kappa_usefulness"] = round(weighted_kappa(u1_, u2_, [1, 2, 3, 4, 5]), 4)
            out["failure_types"] = failure_types(answers, questions, r1, r2)
            inv = out["invalid_citations"]["rate"]
            sup = bool(cp and out["citation_precision"]["mean"] >= 0.80 and inv <= 0.05 and out["median_faithfulness"] >= 4)
            out["ha4"] = {**crit, "citation_precision": out["citation_precision"]["mean"], "invalid_citation_rate": inv,
                          "median_faithfulness": out["median_faithfulness"], "supported": sup, "provisional": True,
                          "provisional_reason": "questions are ai_draft until the team reviews them"}
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
