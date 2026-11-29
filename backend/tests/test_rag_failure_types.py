"""eval/rag_score.failure_types: rule-based sort of RAG answers (fixtures only, no network)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "eval"))

from rag_score import failure_types  # noqa: E402


def row(f, u, rel):
    return {"faithfulness_1to5": str(f), "usefulness_1to5": str(u), "cited_relevant": rel}


def cites(*ns):
    return [{"n": n} for n in ns]


def test_categories():
    questions = {"a": {"answerable": True}, "b": {"answerable": True}, "c": {"answerable": True},
                 "o1": {"answerable": False}, "o2": {"answerable": False}, "bad": {"answerable": True}}
    answers = {
        "a": {"status": "ok", "not_covered": False, "citations": cites(1, 2, 3)},
        "b": {"status": "ok", "not_covered": True, "citations": cites(1)},
        "c": {"status": "ok", "not_covered": False, "citations": cites(1, 2)},
        "o1": {"status": "ok", "not_covered": True, "citations": cites(1)},
        "o2": {"status": "ok", "not_covered": False, "citations": cites(1)},
        "bad": {"status": "pending_llm"},
    }
    r1 = {"a": row(5, 5, "1,2"), "b": row(3, 3, "1"), "c": row(4, 2, "1,2"), "o1": row(5, 5, "0"), "o2": row(4, 4, "0")}
    r2 = {"a": row(5, 4, "1,3"), "b": row(3, 4, "1"), "c": row(4, 5, "1,2"), "o1": row(5, 5, "0"), "o2": row(4, 4, "0")}
    ft = failure_types(answers, questions, r1, r2)
    ids = lambda k: ft[k]["question_ids"]  # noqa: E731
    assert ft["n_classified"] == 5
    assert ids("ooc_declined_with_closest_citations") == ["o1"]
    assert ids("ooc_answered_as_if_covered") == ["o2"]
    assert ids("answerable_declined") == ["b"]
    assert ids("answerable_unsupported_citation") == []  # a: 1,2 | 1,3 cover 1,2,3
    assert ids("answerable_unsupported_citation_any_judge") == ["a"]
    assert ids("low_faithfulness") == ["b"]
    assert ids("low_usefulness") == ["b", "c"]  # c: mean(2, 5) = 3.5
    assert ids("judges_disagree_usefulness") == ["c"]
    assert "rules" in ft


def test_unsupported_neither():
    q = {"a": {"answerable": True}}
    ans = {"a": {"status": "ok", "not_covered": False, "citations": cites(1, 2)}}
    ft = failure_types(ans, q, {"a": row(5, 5, "1")}, {"a": row(5, 5, "1")})
    assert ft["answerable_unsupported_citation"]["question_ids"] == ["a"]
