"""Unit tests for the S6 evaluation helpers in eval/ (no database, no network)."""
import math
import random
import sys
from pathlib import Path

import pytest

EVAL = Path(__file__).resolve().parents[2] / "eval"
sys.path.insert(0, str(EVAL))

import make_queries_articles as mq  # noqa: E402
import metrics as m  # noqa: E402
import author_pool  # noqa: E402
import qrels  # noqa: E402
import qrels_author  # noqa: E402
import rag_score  # noqa: E402
import run_eval_articles as rea  # noqa: E402
import sample_author_pairs as sap  # noqa: E402
import score_author_pairs as sc  # noqa: E402


def test_ndcg_graded():
    expected = (1 + 3 / math.log2(3)) / (3 + 1 / math.log2(3))
    assert m.ndcg_at_k(["b", "a"], {"a": 2, "b": 1}, 10) == pytest.approx(1 / (3 + 1 / math.log2(3)) * (1 + 3 / math.log2(3)))
    assert m.ndcg_at_k(["b", "a"], {"a": 2, "b": 1}) == pytest.approx(expected)
    assert m.ndcg_at_k(["a", "b"], {"a": 2, "b": 1}) == pytest.approx(1.0)
    assert m.ndcg_at_k(["x"], {}) == 0.0
    assert m.ndcg_at_k(["x", "y", "a"], {"a": 1}, 2) == 0.0  # outside the cut-off


def test_mrr_and_recall():
    assert m.mrr_at_k(["x", "a", "b"], {"a", "b"}) == 0.5
    assert m.mrr_at_k(["x"], {"a"}) == 0.0
    assert m.recall_at_k(["a", "x", "b"], {"a", "b", "c"}, 10) == pytest.approx(2 / 3)
    assert m.recall_at_k(["a", "x"], {"a", "b"}, 1) == 1.0  # capped at min(|rel|, k)
    assert m.recall_at_k([], set(), 10) == 0.0


def test_randomization_exact_toy():
    r = m.paired_randomization([1, 1, 1, 1], [0, 0, 0, 0])
    assert r["method"] == "exact" and r["p"] == pytest.approx(2 / 16)
    r = m.paired_randomization([1, 0, 1, 0], [1, 0, 1, 0])
    assert r["p"] == 1.0 and r["mean_diff"] == 0


def test_randomization_monte_carlo_reproducible():
    a = [0.9] * 30 + [0.2] * 10
    b = [0.1] * 40
    r1, r2 = m.paired_randomization(a, b, 2000, 12345), m.paired_randomization(a, b, 2000, 12345)
    assert r1 == r2 and r1["method"].startswith("monte_carlo") and r1["p"] < 0.01


def test_holm():
    assert m.holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    assert m.holm([0.5]) == [0.5]
    assert m.holm([0.4, 0.9]) == pytest.approx([0.8, 0.9])


def test_kappa():
    assert m.cohen_kappa([1, 1, 0, 0], [1, 0, 0, 0]) == pytest.approx(0.5)
    assert m.cohen_kappa(["a", "b"], ["a", "b"]) == 1.0
    assert m.cohen_kappa([1, 0, 1, 0], [0, 1, 0, 1]) == pytest.approx(-1.0)


def test_weighted_kappa():
    assert m.weighted_kappa([1, 2, 3, 4, 5], [1, 2, 3, 4, 5], [1, 2, 3, 4, 5]) == pytest.approx(1.0)
    x, y = [1, 3, 5, 3], [2, 3, 4, 5]
    # observed linear disagreement: (1+0+1+2)/4/4 = 0.25; expected from the marginals
    cx, cy = {1: 1, 3: 2, 5: 1}, {2: 1, 3: 1, 4: 1, 5: 1}
    exp = sum(abs(a - b) / 4 * cx[a] * cy[b] for a in cx for b in cy) / 16
    assert m.weighted_kappa(x, y, [1, 2, 3, 4, 5]) == pytest.approx(1 - 0.25 / exp)


def test_prf():
    r = m.prf(8, 2, 2)
    assert r["precision"] == 0.8 and r["recall"] == 0.8 and r["f1"] == 0.8
    assert m.prf(0, 0, 0)["f1"] == 0.0


def test_four_gram_check():
    src = ["Numerical simulation of heat exchange processes in a helicoid heat exchanger"]
    assert mq.copied_4grams("simulation of heat exchange processes", src)
    assert not mq.copied_4grams("computer simulation of heat transfer in a spiral heat exchanger", src)
    assert not mq.copied_4grams("one two three", src)


def test_typos_deterministic_and_small():
    q = "predictive control for following unusual paths"
    a, b = mq.make_typos(q, random.Random(1)), mq.make_typos(q, random.Random(1))
    assert a == b and a != q
    assert abs(len(a) - len(q)) <= 2 and len(a.split()) == len(q.split())


def test_reverse_translit():
    assert mq.latin_to_cyrillic("Abzhanova Dilara") == "Абжанова Дилара"
    assert mq.latin_to_cyrillic("Shayakhmetov Madi") == "Шаяхметов Мади"


def test_hypothesis_criteria_parsed_from_file():
    crit = rea.hypothesis_criteria(rea.HYPOTHESES.read_text(encoding="utf-8"))
    assert set(crit) == {"HA1", "HA2", "HA3", "HA4"}
    assert "+0.03" in crit["HA1"]["supported_if"] and "0.90" in crit["HA3"]["supported_if"]


def test_pending_reason_and_change_log_quotes():
    assert rea.pending_reason(["topic_qrels", "author_qrels"]) == {"pending": "topic_qrels", "also_pending": ["author_qrels"]}
    assert rea.pending_reason(["topic_qrels"]) == {"pending": "topic_qrels"}
    q = rea.change_log_quotes(rea.HYPOTHESES.read_text(encoding="utf-8"), "HA3")
    assert any("HA3 dataset changed" in x for x in q) and any("author-search recall" in x for x in q)


def test_author_helpers():
    assert rea.author_script("Абжанова Дилара") == "cyrillic" and rea.author_script("Dilara Abzhanova") == "latin"
    assert rea.prec_at_k([1, 2, 3, 4], {1, 3, 9}) == 0.5 and rea.prec_at_k([], {1}) == 0.0


def test_ha1_ha2_decision_with_toy_data():
    n = 40
    pq = {"M1": [0.2] * n, "M3e": [0.4] * n, "M3g": [0.5] * n, "H": [0.6] * n}
    ha1, ha2 = rea.decide_ha1(pq), rea.decide_ha2(pq)
    rea.finish_holm(ha1, ha2)
    assert ha1["best_single"] == "M3g" and ha1["supported"] is True and ha2["supported"] is True
    pq["H"] = [0.51] * n
    ha1 = rea.decide_ha1(pq)
    rea.finish_holm(ha1, rea.decide_ha2(pq))
    assert ha1["supported"] is False  # +0.01 < +0.03


def test_qrels_merge():
    r1 = {("q", "1"): "2", ("q", "2"): "0", ("q", "3"): "1", ("q", "4"): ""}
    r2 = {("q", "1"): "2", ("q", "2"): "1", ("q", "3"): "1", ("q", "4"): "1"}
    final, dis, missing = qrels.merge(r1, r2, {("q", "2"): "1"})
    assert final == {("q", "1"): 2, ("q", "2"): 1, ("q", "3"): 1} and dis == [("q", "2")] and missing == [("q", "4")]
    final, dis, _ = qrels.merge(r1, r2, {})
    assert ("q", "2") not in final


def test_rag_score_helpers():
    assert rag_score.parse_list("1, 3;[5]") == {1, 3, 5}
    assert rag_score.rating("4") == 4 and rag_score.rating("7") is None and rag_score.rating("") is None
    answers = {"a": {"status": "ok", "citations": [{"n": 1}, {"n": 2}], "invalid_citations": [9], "not_covered": False},
               "b": {"status": "ok", "citations": [], "invalid_citations": [], "not_covered": True}}
    assert rag_score.invalid_rate(answers)["rate"] == pytest.approx(1 / 3, abs=1e-4)
    qs = {"a": {"answerable": True}, "b": {"answerable": False}}
    p, n = rag_score.citation_precision(answers, qs, {"a": {"cited_relevant": "1"}, "b": {"cited_relevant": ""}})
    assert p == 0.5 and n == 2
    answers["c"] = {"status": "ok", "citations": [{"n": 1}], "invalid_citations": [], "not_covered": True}  # out-of-corpus, cites one
    qs["c"] = {"answerable": False}
    rows = {"a": {"cited_relevant": "1"}, "c": {"cited_relevant": "0"}}
    assert rag_score.citation_precision(answers, qs, rows) == (pytest.approx(1 / 3), 3)  # out-of-corpus citations count
    assert rag_score.citation_precision(answers, qs, rows, answerable_only=True) == (0.5, 2)


def test_author_pair_strata():
    v = lambda given, fk="smith", script="latin": {"given": given, "family_key": fk, "script": script}  # noqa: E731
    assert sap.stratum_of(v("John"), v("James")) == "i"
    assert sap.stratum_of(v("J."), v("James")) == "ii"
    assert sap.stratum_of(v("John"), v("John", fk="smyth")) == "iii"
    assert sap.stratum_of(v("John"), v("Джон", script="cyrillic")) == "iv"
    assert sap.stratum_of(v("J."), v("J.")) == "v"
    assert sap.trgm_sim(sap.trigrams("smith"), sap.trigrams("smith")) == 1.0


def test_author_pair_scoring_helpers():
    a = {"p1": "yes", "p2": "no", "p3": "yes", "p4": "unsure"}
    b = {"p1": "yes", "p2": "yes", "p3": "yes", "p4": "unsure"}
    final, dis, unresolved = sc.merge_labels(a, b, {"p2": "no"})
    assert final == {"p1": "yes", "p2": "no", "p3": "yes"} and dis == ["p2", "p4"] and unresolved == ["p4"]
    strata = {"x": {"population": 100, "sampled": 2}, "y": {"population": 10, "sampled": 2}}
    rows = [{"stratum": "x", "truth": True, "pred": True}, {"stratum": "x", "truth": False, "pred": False},
            {"stratum": "y", "truth": True, "pred": False}, {"stratum": "y", "truth": False, "pred": True}]
    w = sc.weighted_prf(rows, strata)
    assert (w["tp"], w["fp"], w["fn"]) == (50, 5, 5)
    w = sc.weighted_prf(rows[:1] + rows[2:], strata)  # stratum x scored once: weight = population / scored = 100
    assert w["tp"] == 100


def test_author_qrels_merge():
    l1 = {("q", "1"): "yes", ("q", "2"): "no", ("q", "3"): "unsure", ("q", "4"): "yes", ("q", "5"): ""}
    l2 = {("q", "1"): "yes", ("q", "2"): "no", ("q", "3"): "unsure", ("q", "4"): "no", ("q", "5"): "yes"}
    final, need, missing = qrels_author.merge(l1, l2, {("q", "4"): "yes"})
    assert final == {("q", "1"): "yes", ("q", "2"): "no", ("q", "4"): "yes"}
    assert need == [("q", "3"), ("q", "4")] and missing == [("q", "5")]


def test_author_pool_blocking_both_orders():
    assert author_pool.name_parts("Abzhanova Dilara") == ("Abzhanova", "Dilara")
    assert author_pool.matches("abzhanova", "dilara", "Abzhanova")
    assert author_pool.matches("abzhanova", "dilara", "Abzhanova ")      # family spelled the same
    assert author_pool.matches("mukhatayev", "aidos", "Aidos")           # name order swapped in the source
    assert not author_pool.matches("abzhanova", "dilara", "Smith")


def _fake_corpus():
    arts, n = {}, 0
    for src in ("aitu", "enu"):
        for langs in (("en",), ("ru",), ("kk",), ("en", "ru"), ("kk", "ru")):
            for _ in range(60):
                n += 1
                arts[n] = {"article_id": n, "source": src, "primary_lang": langs[0], "langs": sorted(langs),
                           "texts": {l: {"title": f"t{n}{l}", "abstract": f"a{n}{l}"} for l in langs}}
    return arts


def test_sample_targets_disjoint_and_counts():
    arts = _fake_corpus()
    t = mq.sample_targets(arts)
    ids = [x["article_id"] for x in t]
    assert len(ids) == len(set(ids)) == 70  # 25 xling + 30 paraphrase + 15 typo, no article used twice
    assert {k: sum(x["kind"] == k for x in t) for k in ("known_item_xling", "known_item_paraphrase", "known_item_typo_base")} == {
        "known_item_xling": 25, "known_item_paraphrase": 30, "known_item_typo_base": 15}
    assert t == mq.sample_targets(arts)  # deterministic


def test_author_sampling_excludes_dev_gold_names_not_system_errors():
    names = mq.dev_gold_names()
    assert "Algazy, K." in names and "Algazy, Kunbolat" in names
    assert not hasattr(mq, "gold_error_names")  # no selection on system output


def test_cyrillic_todo_has_no_ai_reference_column(tmp_path, monkeypatch):
    monkeypatch.setattr(mq, "CYR_TODO", tmp_path / "todo.csv")
    mq.cyrillic_todo([{"name": "Abzhanova Dilara", "cross_script": True}, {"name": "X Y", "cross_script": False}])
    assert (tmp_path / "todo.csv").read_text(encoding="utf-8").splitlines() == [
        "query_id,latin_name,cyrillic_as_typed_by_team", "aut-01,Abzhanova Dilara,"]


def test_rag_eval_refuses_filled_csv(tmp_path):
    import rag_eval
    f = tmp_path / "rag_rater1.csv"
    assert not rag_eval.has_ratings(f)
    f.write_text("question_id,question,answer,cited_papers,faithfulness_1to5,usefulness_1to5,cited_relevant\nq1,a,b,c,,,\n", encoding="utf-8")
    assert not rag_eval.has_ratings(f)
    f.write_text("question_id,question,answer,cited_papers,faithfulness_1to5,usefulness_1to5,cited_relevant\nq1,a,b,c,4,,\n", encoding="utf-8")
    assert rag_eval.has_ratings(f)


def test_rag_score_rater_problem_and_strictness():
    rows = {"a": {}, "b": {}}
    assert rag_score.rater_problem({"answers_sha256": "x"}, "f.json", "x", ["a", "b"], rows, rows) is None
    assert "not made from" in rag_score.rater_problem({"answers_sha256": "old"}, "f.json", "x", ["a", "b"], rows, rows)
    assert "not made from" in rag_score.rater_problem(None, "f.json", "x", ["a", "b"], rows, rows)
    assert "question set differs" in rag_score.rater_problem({"answers_sha256": "x"}, "f.json", "x", ["a", "b", "c"], rows, rows)
    answers = {"a": {"status": "ok", "citations": [{"n": 1}], "invalid_citations": []}}
    with pytest.raises(ValueError):
        rag_score.citation_precision(answers, {"a": {"answerable": True}}, {})  # missing rater row is an error


def test_typo_targets_are_disjoint_in_strata_config():
    assert sum(n for *_, n in mq.TYPO_STRATA) == mq.N_TYPO == 15


class _FakeConn:
    """execute(sql) -> rows, dispatched on the table named in the SQL."""
    def __init__(self, variants, links):
        self.variants, self.links = variants, links

    def execute(self, sql, params=None):
        return iter(self.variants if "FROM author_variants" in sql else self.links)


def test_author_queries_skip_dev_gold_groups():
    bad_given = "Kunbolat"  # dev-gold raw name "Algazy, Kunbolat"
    variants = [(1, "Algazy, Kunbolat", "Algazy", bad_given, "algazy", "latin")]
    links = [(1, 9001), (1, 9002), (1, 9003)]
    for i in range(2, 27):
        variants.append((i, f"Fam{i}, Given{i}", f"Fam{i}", f"Given{i}", f"fam{i}", "latin"))
        links += [(i, 1000 + 2 * i), (i, 1001 + 2 * i)]
    out = mq.author_queries(_FakeConn(variants, links), random.Random(1))
    assert len(out) == mq.N_AUTHOR
    assert not any("Algazy" in a["name"] for a in out)
    assert sum(a["cross_script"] for a in out) == 10


def test_cyrillic_todo_keyed_by_name(tmp_path, monkeypatch):
    f = tmp_path / "todo.csv"
    monkeypatch.setattr(mq, "CYR_TODO", f)
    f.write_text("query_id,latin_name,cyrillic_as_typed_by_team\naut-01,Old Name,Старое Имя\naut-02,Keep Me,Кип Ми\n", encoding="utf-8")
    authors = [{"name": "New Name", "cross_script": True}, {"name": "Keep Me", "cross_script": True}]
    typed, dropped = mq.cyrillic_todo(authors)
    assert dropped == ["aut-01"]
    assert typed.get(("aut-01", "New Name"), "") == "" and typed[("aut-02", "Keep Me")] == "Кип Ми"
    assert f.read_text(encoding="utf-8").splitlines() == [
        "query_id,latin_name,cyrillic_as_typed_by_team", "aut-01,New Name,", "aut-02,Keep Me,Кип Ми"]


def test_author_pool_labels_keyed_by_name(tmp_path):
    f = tmp_path / "p.csv"
    f.write_text("query_id,name,article_id,same_person\naut-01,A B,5,yes\naut-01,C D,6,\n", encoding="utf-8")
    assert author_pool.read_labels(f) == {("aut-01", "A B", "5"): "yes"}


def test_author_qrels_name_mismatch():
    rows = {("aut-01", "1"): {"name": "A B"}, ("aut-02", "2"): {"name": "Old"}}
    assert qrels_author.name_mismatches(rows, {"aut-01": "A B", "aut-02": "New"}) == ["aut-02"]


def test_rag_score_checks_answer_text_and_cited_relevant():
    answers = {"a": {"status": "ok", "answer": "Line one.\nLine  two.", "citations": [{"n": 1}]}}
    ok = {"a": {"answer": "Line one.\r\n Line two. ", "cited_relevant": "none"}}
    assert rag_score.rater_problem({"answers_sha256": "x"}, "f", "x", ["a"], ok, ok, answers) is None
    edited = {"a": {"answer": "Something else", "cited_relevant": "1"}}
    assert "answer text" in rag_score.rater_problem({"answers_sha256": "x"}, "f", "x", ["a"], edited, ok, answers)
    blank = {"a": {"answer": "Line one. Line two.", "cited_relevant": ""}}
    assert "empty cited_relevant" in rag_score.rater_problem({"answers_sha256": "x"}, "f", "x", ["a"], ok, blank, answers)
    with pytest.raises(ValueError):
        rag_score.citation_precision(answers, {"a": {"answerable": True}}, blank)
    assert rag_score.citation_precision(answers, {"a": {"answerable": True}}, ok) == (0.0, 1)


def test_pool_topic_hash_ignores_author_lines(tmp_path):
    import pool
    t = '{"id": "top-01", "type": "topic", "q": "x"}'
    f = tmp_path / "q.jsonl"
    f.write_text(t + '\n{"id": "aut-01", "type": "author", "q": "a"}\n', encoding="utf-8")
    h1 = pool.topic_queries_sha256(f)
    f.write_text(t + '\n{"id": "aut-01", "type": "author", "q": "changed"}\n', encoding="utf-8")
    assert pool.topic_queries_sha256(f) == h1
    f.write_text(t.replace("x", "y") + "\n", encoding="utf-8")
    assert pool.topic_queries_sha256(f) != h1
