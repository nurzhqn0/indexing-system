"""Run on the S1 data (aitu + enu) with S2 author unification applied."""
import pytest

pytestmark = pytest.mark.db
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def adv(q, **kw):
    r = client.get("/api/articles/advanced", params={"query": q, "size": 100, **kw})
    assert r.status_code == 200, r.text
    return r.json()


def test_tak_phrase_and_year():
    r = adv('TITLE-ABS-KEY("neural network") AND PUBYEAR > 2022')
    assert r["total"] >= 1
    assert any(x["source_key"] == "aitu" for x in r["results"])
    assert all(x["year"] > 2022 for x in r["results"])


def test_author_cross_script():
    a = adv("AUTH(Jurakhonov)")
    b = adv("AUTH(Джурахонов)")
    assert a["total"] >= 1
    assert {x["article_id"] for x in a["results"]} == {x["article_id"] for x in b["results"]}


def test_srctitle_and_not_key():
    r = adv("SRCTITLE(astana) AND NOT KEY(removed)")
    assert r["total"] >= 1 and all(x["source_key"] == "aitu" for x in r["results"])


def test_language_kazakh():
    r = adv("LANGUAGE(kazakh)")
    assert r["total"] >= 1
    for x in r["results"]:
        d = client.get(f"/api/articles/{x['article_id']}").json()
        assert "kk" in d["titles"] or "kk" in d["abstracts"]


def test_facets_sum_to_total():
    r = adv("TITLE-ABS-KEY(learning OR data)")
    assert r["total"] > 0
    for k in ("year", "source"):
        assert sum(f["count"] for f in r["facets"][k]) == r["total"]
    assert all(f["count"] <= r["total"] for f in r["facets"]["lang"])
    assert "facets.lang" in r["notes"]


def test_lang_facet_agrees_with_language_filter():
    r = adv("LANGUAGE(en) OR LANGUAGE(ru) OR LANGUAGE(kk)")
    for f in r["facets"]["lang"]:
        assert adv(f"LANGUAGE({f['value']})")["total"] == f["count"]
    assert adv("LANGUAGE(kazakh)")["total"] == next(f["count"] for f in r["facets"]["lang"] if f["value"] == "kk")


def test_auth_name_forms_agree():
    base = {x["article_id"] for x in adv("AUTH(Satybaldina)")["results"]}
    assert base
    for q in ("AUTH(Satybaldina D)", "AUTH(Satybaldina, D.)", "AUTH(D. Satybaldina)", 'AUTH("Satybaldina Dina")'):
        assert {x["article_id"] for x in adv(q)["results"]} == base, q


def test_implicit_and_before_group():
    assert adv("neural (network OR nets)")["total"] >= 1


def test_srctitle_aliases():
    for q, src in [("SRCTITLE(gumilyov)", "enu"), ("SRCTITLE(bulletin)", "enu"),
                   ("SRCTITLE(евразийского)", "enu"), ("SRCTITLE(astana)", "aitu"),
                   ('SRCTITLE("Научный журнал")', "aitu")]:
        r = adv(q)
        assert r["total"] >= 1 and all(x["source_key"] == src for x in r["results"]), q


def test_adversarial_prefix_query_is_fast_or_rejected():
    import time
    words = ["co", "de", "pr", "in", "an", "ma", "re", "st", "ne", "al"] * 5
    q = "TITLE-ABS-KEY(" + " OR ".join(w + "*" for w in words) + ")"
    t = time.perf_counter()
    r = client.get("/api/articles/advanced", params={"query": q})
    assert time.perf_counter() - t < 2.5
    assert r.status_code in (200, 400)
    q2 = "TITLE-ABS-KEY(" + " OR ".join(w + "ab*" for w in ["co", "de", "pr", "in", "an"]) + ")"
    t = time.perf_counter()
    assert client.get("/api/articles/advanced", params={"query": q2}).status_code in (200, 400)
    assert time.perf_counter() - t < 2


def test_sort_date():
    r = adv("TITLE-ABS-KEY(learning)", sort="date")
    years = [x["year"] for x in r["results"] if x["year"]]
    assert years == sorted(years, reverse=True)


def test_syntax_error_400():
    r = client.get("/api/articles/advanced", params={"query": "TITLE((broken"})
    assert r.status_code == 400 and r.json()["position"] == 13


def test_article_detail():
    aid = adv("TITLE(mat*)")["results"][0]["article_id"]
    d = client.get(f"/api/articles/{aid}").json()
    assert d["article_id"] == aid and d["titles"] and d["journal"]["title"]
    assert client.get("/api/articles/999999999").status_code == 404
