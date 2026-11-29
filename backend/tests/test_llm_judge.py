"""LLM judge (eval/llm_judge.py): prompts, parsing, retries, empty cells, batching, blindness. HTTP is mocked; no network."""
import csv
import json
import sys
from pathlib import Path

import httpx
import pytest

EVAL = Path(__file__).resolve().parents[2] / "eval"
sys.path.insert(0, str(EVAL))

import llm_judge as J  # noqa: E402
from app import gemini  # noqa: E402

KEY = "sk-secret-test-key"


@pytest.fixture(autouse=True)
def env(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", KEY)


def reply(items, version="m-001"):
    return httpx.Response(200, json={"modelVersion": version, "candidates": [{"content": {"parts": [{"text": json.dumps(items)}]}}]})


def judge(handler, model="gemini-pro-latest"):
    return J.Judge(model, transport=httpx.MockTransport(handler), sleep=lambda s: None, pause=0)


def write(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


POOL_FIELDS = ["query_id", "query", "article_id", "title_en", "abstract_en_short", "relevance"]


def pool_rows(n):
    return [{"query_id": f"top-{i:02d}", "query": f"query {i}", "article_id": str(i), "title_en": f"title {i}", "abstract_en_short": "abs", "relevance": ""}
            for i in range(n)]


def test_parse_reply_tolerates_fence_and_bad_items():
    txt = '```json\n[{"item": 0, "relevance": 2}, {"item": 5, "relevance": 1}, {"item": true}, "x"]\n```'
    assert J.parse_reply(txt, 2) == {0: {"item": 0, "relevance": 2}}
    assert J.parse_reply("no json here", 3) == {}
    assert J.parse_reply("[not json]", 3) == {}


def test_validators():
    t = J.TASKS["pool_rater1.csv"]
    assert J.validate(t, {}, {"relevance": 2}) == {"relevance": "2"}
    assert J.validate(t, {}, {"relevance": 3}) is None
    assert J.validate(t, {}, {}) is None
    ap = J.TASKS["author_pool_rater1.csv"]
    assert J.validate(ap, {}, {"same_person": "Yes"}) == {"same_person": "yes"}
    assert J.validate(ap, {}, {"same_person": "maybe"}) is None
    cy = J.TASKS["author_queries_cyrillic_TODO.csv"]
    assert J.validate(cy, {}, {"cyrillic": "Тілеубаева Арайлым"}) == {"cyrillic_as_typed_by_team": "Тілеубаева Арайлым"}
    assert J.validate(cy, {}, {"cyrillic": "Tleubayeva"}) is None


def test_rag_cited_relevant_rules():
    t = J.TASKS["rag_rater1.csv"]
    row = {"cited_papers": "[1] A (2020): x\n[2] B (2021): y"}
    ok = {"faithfulness": 4, "usefulness": 5, "cited_relevant": [2, 1]}
    assert J.validate(t, row, ok) == {"faithfulness_1to5": "4", "usefulness_1to5": "5", "cited_relevant": "1,2"}
    assert J.validate(t, row, {**ok, "cited_relevant": []})["cited_relevant"] == "0"
    assert J.validate(t, row, {**ok, "cited_relevant": [3]}) is None      # not a cited number
    assert J.validate(t, row, {**ok, "faithfulness": 6}) is None
    nocite = {"cited_papers": ""}                                          # no citations: cited_relevant not asked, left empty
    assert J.validate(t, nocite, {"faithfulness": 5, "usefulness": 3}) == {"faithfulness_1to5": "5", "usefulness_1to5": "3"}
    assert J.row_done(t, {**nocite, "faithfulness_1to5": "5", "usefulness_1to5": "3", "cited_relevant": ""})


def test_prompt_is_blind():
    t = J.TASKS["pool_rater2.csv"]
    rows = [{**r, "relevance": "2", "query_id": "SECRET-ID"} for r in pool_rows(3)]
    p = J.build_prompt(t, rows)
    for banned in ("SECRET-ID", "article_id", "relevance: 2", "B0", "M1", "M3", "RRF", "rater", "rank"):
        assert banned not in p
    assert "### Item 2" in p and "query 1" in p
    assert p.index("query 0") < p.index("query 1") < p.index("query 2")   # CSV order kept
    pair = J.TASKS["authors_rater_A.csv"]
    assert "pair_id" not in J.build_prompt(pair, [{c: "x" for c in J.PAIR_SHOWN + ["pair_id", "same_person"]}])


def test_batching_and_fill(tmp_path):
    f = tmp_path / "pool_rater1.csv"
    write(f, POOL_FIELDS, pool_rows(25))
    sizes = []

    def handler(request):
        body = json.loads(request.content)
        text = body["contents"][0]["parts"][0]["text"]
        n = text.count("### Item ")
        sizes.append(n)
        assert body["generationConfig"]["temperature"] == 0
        assert request.headers["x-goog-api-key"] == KEY
        return reply([{"item": i, "relevance": i % 3} for i in range(n)])

    j = judge(handler)
    res = J.run_task(J.TASKS["pool_rater1.csv"], j, resume=False, path=f)
    assert sizes == [10, 10, 5] and j.calls == 3
    assert res == {"rows": 25, "filled": 25, "failed": 0, "failed_rows": []}
    assert j.versions == {"m-001"}
    rows = list(csv.DictReader(f.open(encoding="utf-8")))
    assert [r["relevance"] for r in rows[:4]] == ["0", "1", "2", "0"]
    assert list(rows[0]) == POOL_FIELDS                                     # schema unchanged


def test_failed_row_left_empty_after_two_retries(tmp_path):
    f = tmp_path / "pool_rater1.csv"
    write(f, POOL_FIELDS, pool_rows(3))
    calls = []

    def handler(request):
        text = json.loads(request.content)["contents"][0]["parts"][0]["text"]
        calls.append(text.count("### Item "))
        if len(calls) == 1:  # item 1 is invalid here and in every retry; the others are fine
            return reply([{"item": 0, "relevance": 1}, {"item": 1, "relevance": 9}, {"item": 2, "relevance": 2}])
        return reply([{"item": 0, "relevance": 9}])

    res = J.run_task(J.TASKS["pool_rater1.csv"], judge(handler), resume=False, path=f)
    rows = list(csv.DictReader(f.open(encoding="utf-8")))
    assert len(calls) == 3                                                  # first try + 2 retries, retries only for the bad row
    assert calls[1:] == [1, 1]
    assert rows[1]["relevance"] == "" and rows[0]["relevance"] == "1"       # never a default value
    assert res["failed"] == 1 and res["failed_rows"] == ["top-01:1"] and res["filled"] == 2


def test_unparsable_reply_and_http_error_leave_cells_empty(tmp_path):
    f = tmp_path / "pool_rater1.csv"
    write(f, POOL_FIELDS, pool_rows(2))
    res = J.run_task(J.TASKS["pool_rater1.csv"], judge(lambda r: httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "sorry"}]}}]})),
                     resume=False, path=f)
    assert res["failed"] == 2
    f2 = tmp_path / "p2.csv"
    write(f2, POOL_FIELDS, pool_rows(2))
    res = J.run_task(J.TASKS["pool_rater1.csv"], judge(lambda r: httpx.Response(400, text=f"bad {KEY}")), resume=False, path=f2)
    assert res["failed"] == 2 and all(r["relevance"] == "" for r in csv.DictReader(f2.open(encoding="utf-8")))


def test_resume_skips_filled_rows(tmp_path):
    f = tmp_path / "pool_rater1.csv"
    rows = pool_rows(4)
    rows[0]["relevance"] = "2"
    rows[2]["relevance"] = "0"
    write(f, POOL_FIELDS, rows)
    seen = []

    def handler(request):
        text = json.loads(request.content)["contents"][0]["parts"][0]["text"]
        seen.append(text)
        return reply([{"item": i, "relevance": 1} for i in range(text.count("### Item "))])

    J.run_task(J.TASKS["pool_rater1.csv"], judge(handler), resume=True, path=f)
    assert len(seen) == 1 and "query 0" not in seen[0] and "query 1" in seen[0] and "query 3" in seen[0]
    out = [r["relevance"] for r in csv.DictReader(f.open(encoding="utf-8"))]
    assert out == ["2", "1", "0", "1"]


def test_429_backoff_uses_retry_after(tmp_path):
    f = tmp_path / "pool_rater1.csv"
    write(f, POOL_FIELDS, pool_rows(1))
    state, waits = {"n": 0}, []

    def handler(request):
        state["n"] += 1
        if state["n"] == 1:
            return httpx.Response(429, headers={"Retry-After": "7"})
        return reply([{"item": 0, "relevance": 2}])

    j = J.Judge("gemini-pro-latest", transport=httpx.MockTransport(handler), sleep=waits.append, pause=0)
    J.run_task(J.TASKS["pool_rater1.csv"], j, resume=False, path=f)
    assert 7.0 in waits


def test_dry_run_makes_no_calls(capsys, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network used")
    monkeypatch.setattr(gemini, "_post", boom)
    J.main(["--dry-run", "--only", "pool_rater1.csv"])
    assert "relevance" in capsys.readouterr().out


def test_gemma_gets_no_json_mime_type(tmp_path):
    f = tmp_path / "pool_rater2.csv"
    write(f, POOL_FIELDS, pool_rows(1))
    seen = []

    def handler(request):
        seen.append((request.url.path, json.loads(request.content)["generationConfig"]))
        return reply([{"item": 0, "relevance": 2}])

    J.run_task(J.TASKS["pool_rater2.csv"], judge(handler, model="gemma-4-31b-it"), resume=False, path=f)
    assert seen[0][0].endswith("gemma-4-31b-it:generateContent") and "responseMimeType" not in seen[0][1]


def test_task_table_matches_spec():
    assert J.JUDGES == {1: "gemini-pro-latest", 2: "gemma-4-31b-it"}
    assert set(J.TASKS) == {"pool_rater1.csv", "pool_rater2.csv", "authors_rater_A.csv", "authors_rater_B.csv", "author_pool_rater1.csv",
                            "author_pool_rater2.csv", "rag_rater1.csv", "rag_rater2.csv", "author_queries_cyrillic_TODO.csv"}
    assert len({J.prompt_sha(t) for t in J.TASKS.values()}) >= 5
