"""S6 / HA4: run the /api/ask logic (app.rag.ask) on eval/rag_questions.jsonl, save the answers to
eval/results/<date>_rag_answers.json and write the rater CSVs eval/judging/rag_rater1.csv and rag_rater2.csv
(question, answer, cited papers with abstracts, empty columns faithfulness_1to5, usefulness_1to5, cited_relevant).
`cited_relevant`: the citation numbers n (as printed in the cited_papers column, e.g. "1,3") the rater judges relevant to the question.
If the LLM fails for a question (GeminiError only; other exceptions are real bugs and propagate) that answer is `pending_llm` and counts as a failure.
Pin the model with GEMINI_LLM_MODEL for the paper run; otherwise the auto-picked model is recorded in meta.model / meta.model_version.
No rater CSV is written when nothing was answered. An existing rag_<rater>.csv with any rating filled is never overwritten
unless --force. eval/judging/rag_rater_meta.json records which answers file (name + sha256) the CSVs were made from; rag_score.py
checks it. The answers file is rewritten after every question.
`cd backend && .venv/bin/python ../eval/rag_eval.py`"""
import csv
import json
import random
import sys
import time

from evalcommon import HERE, JUDGING, RESULTS, connect, repro_info, sha256_file, stamp

QUESTIONS = HERE / "rag_questions.jsonl"
COLS = ["question_id", "question", "answer", "cited_papers", "faithfulness_1to5", "usefulness_1to5", "cited_relevant"]
SEED = 12345
META = JUDGING / "rag_rater_meta.json"
RATING_COLS = ("faithfulness_1to5", "usefulness_1to5", "cited_relevant")


def cited_block(conn, citations):
    ids = [c["article_id"] for c in citations]
    ab = {}
    for aid, lang, text in conn.execute("SELECT article_id, lang, text FROM article_texts WHERE field = 'abstract' AND article_id = ANY(%s)", (ids,)):
        if aid not in ab or lang == "en":
            ab[aid] = text
    return "\n".join(f"[{c['n']}] {c['title']} ({c['year']}): {ab.get(c['article_id'], '')[:600]}" for c in citations)


def has_ratings(path) -> bool:
    """True if the rater CSV exists and any rating cell is filled."""
    if not path.exists():
        return False
    with path.open(encoding="utf-8", newline="") as f:
        return any((r.get(c) or "").strip() for r in csv.DictReader(f) for c in RATING_COLS)


def write_meta(answers_path, raters=("rater1", "rater2")):
    """Record the answers file the rater CSVs belong to (deterministic; no LLM call)."""
    META.write_text(json.dumps({"answers_file": answers_path.name, "answers_sha256": sha256_file(answers_path),
                                "csv_files": [f"rag_{r}.csv" for r in raters]}, indent=1), encoding="utf-8")


def build_doc(qs, answers):
    okr = [a for a in answers.values() if a["status"] == "ok"]
    models = sorted({a.get("model") for a in okr if a.get("model")})
    versions = sorted({(a.get("meta") or {}).get("model_version") for a in okr if (a.get("meta") or {}).get("model_version")})
    n_ok = len(okr)
    return {"date": time.strftime("%Y-%m-%d"), "questions_sha256": sha256_file(QUESTIONS), "n_questions": len(qs), "n_answered": n_ok,
            "status": "ok" if n_ok == len(qs) else "pending_llm" if not n_ok else "partial",
            "n_degraded": sum(bool(a.get("degraded")) for a in okr), "n_truncated": sum(bool(a.get("truncated")) for a in okr),
            "n_failed": len(qs) - n_ok, "meta": {"model": models, "model_version": versions, **repro_info()},
            "questions": {q["id"]: {k: q[k] for k in ("q", "lang", "answerable", "source")} for q in qs}, "answers": answers}


def main():
    force = "--force" in sys.argv
    if "--backfill-meta" in sys.argv:  # write the sidecar for an existing answers file: --backfill-meta <answers.json>
        write_meta(RESULTS / sys.argv[sys.argv.index("--backfill-meta") + 1])
        print("wrote", META)
        return
    filled = [r for r in ("rater1", "rater2") if has_ratings(JUDGING / f"rag_{r}.csv")]
    if filled and not force:
        sys.exit(f"refusing to overwrite rater CSVs with ratings ({', '.join(filled)}); pass --force to discard them")
    from app import rag
    from app.gemini import GeminiError
    qs = [json.loads(l) for l in QUESTIONS.read_text(encoding="utf-8").splitlines() if l.strip()]
    conn = connect()
    answers, fails = {}, 0
    RESULTS.mkdir(exist_ok=True)
    tag = stamp()
    path = RESULTS / f"{tag}_rag_answers.json"
    for q in qs:
        if fails >= 3:  # LLM is down: do not hammer the API
            answers[q["id"]] = {"status": "pending_llm", "reason": "skipped after 3 consecutive LLM failures"}
        else:
            try:
                r = rag.ask(conn, q["q"])
                answers[q["id"]] = {"status": "ok", **r}
                fails = 0
            except GeminiError as e:
                fails += 1
                answers[q["id"]] = {"status": "pending_llm", "reason": str(e)[:200]}
        path.write_text(json.dumps({**build_doc(qs, answers), "stamp": tag}, ensure_ascii=False, indent=1), encoding="utf-8")  # incremental
    ok = [i for i, a in answers.items() if a["status"] == "ok"]
    out = build_doc(qs, answers)
    if ok:
        rows = [{"question_id": q["id"], "question": q["q"], "answer": answers[q["id"]]["answer"],
                 "cited_papers": cited_block(conn, answers[q["id"]]["citations"])} for q in qs if q["id"] in ok]
        JUDGING.mkdir(exist_ok=True)
        for i, rater in enumerate(("rater1", "rater2")):
            random.Random(SEED + i).shuffle(rows)
            with (JUDGING / f"rag_{rater}.csv").open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=COLS)
                w.writeheader()
                w.writerows(rows)
        write_meta(path)
    print(f"status={out['status']} answered={len(ok)}/{len(qs)} -> {path}")
    if not ok:
        print("first reason:", next(iter(answers.values())).get("reason"))


if __name__ == "__main__":
    main()
