import json

import numpy as np
import pytest

pytestmark = pytest.mark.db
import psycopg
from pgvector.psycopg import register_vector
from fastapi.testclient import TestClient

from app import article_search
from app.main import DSN, app
from app.routes_articles import DSN as ADSN

client = TestClient(app)


@pytest.fixture(scope="module")
def conn():
    with psycopg.connect(DSN) as c:
        yield c


def test_every_method_returns_a_list(conn):
    r = article_search.run_all_articles(conn, "neural network", qvec_g=np.random.rand(768).astype("float32"))
    assert set(r) == set(article_search.METHODS)
    for m, lst in r.items():
        assert isinstance(lst, list) and len(lst) <= 50, m
        assert all(isinstance(a, int) for a, _ in lst), m
    assert r["M1"] and r["M3e"]


def test_no_gemini_vector_means_empty_m3g(conn):
    r = article_search.run_all_articles(conn, "neural network")
    assert r["M3g"] == []


def test_degraded_when_gemini_unavailable(monkeypatch):
    monkeypatch.setattr(article_search.gemini, "embed_query", lambda q: None)
    d = client.get("/api/articles/search", params={"q": "нейронные сети"}).json()
    assert d["degraded"] is True and d["degraded_reason"] == "query_embed_failed" and d["method"] == "H" and d["results"]
    d = client.get("/api/articles/search", params={"q": "нейронные сети", "method": "M3e"}).json()
    assert d["degraded"] is False


def test_not_degraded_with_gemini_vector(monkeypatch):
    monkeypatch.setattr(article_search.gemini, "embed_query", lambda q: np.random.rand(768).astype("float32"))
    monkeypatch.setattr(article_search.gemini, "model_name", lambda: "test-model-without-vectors")
    d = client.get("/api/articles/search", params={"q": "neural network", "method": "H"}).json()
    assert d["degraded"] is True and d["degraded_reason"] == "no_gemini_vectors"   # query ok, no stored vectors
    assert d["results"]   # H still answers from M1 + e5


def test_query_length_validated():
    assert client.get("/api/articles/search", params={"q": ""}).status_code == 422
    assert client.get("/api/articles/search", params={"q": "   "}).status_code == 422
    assert client.get("/api/articles/search", params={"q": "x" * 301}).status_code == 422
    assert client.get("/api/articles/search", params={"q": "x", "method": "ZZ"}).status_code == 422


def test_result_shape_and_ranks(monkeypatch):
    monkeypatch.setattr(article_search.gemini, "embed_query", lambda q: None)
    r = client.get("/api/articles/search", params={"q": "neural network", "method": "He", "limit": 5}).json()["results"]
    assert 0 < len(r) <= 5
    assert {"article_id", "title", "authors", "year", "score", "ranks"} <= set(r[0])


def test_removed_articles_excluded(conn):
    removed = {a for (a,) in conn.execute("SELECT article_id FROM articles WHERE status='removed'")}
    r = article_search.run_all_articles(conn, "neural network")
    assert not any(a in removed for lst in r.values() for a, _ in lst)


def test_journal_search_unchanged():
    d = client.get("/api/search", params={"q": "Scientific Journal of Astana IT University", "method": "hybrid"})
    assert d.status_code == 200
    top = d.json()["results"][:5]
    assert top and any("Astana IT University" in json.dumps(r, ensure_ascii=False) for r in top)


@pytest.fixture
def rb():
    """A connection whose writes are rolled back at the end of the test."""
    c = psycopg.connect(DSN)
    register_vector(c)
    yield c
    c.rollback()
    c.close()


def _two_chunk_article(c):
    return c.execute("""SELECT article_id FROM article_chunks GROUP BY article_id HAVING count(*) >= 2 LIMIT 1""").fetchone()


def _unit(i, dims=768):
    v = np.zeros(dims, dtype="float32")
    v[i] = 1.0
    return v


def test_max_over_chunks_each_article_once(rb):
    row = _two_chunk_article(rb)
    if row is None:
        pytest.skip("no article with two chunks")
    aid = row[0]
    c1, c2 = [r[0] for r in rb.execute("SELECT chunk_id FROM article_chunks WHERE article_id=%s ORDER BY chunk_id", (aid,)).fetchall()][:2]
    q = _unit(0, 384)
    near = (q * 0.9 + _unit(1, 384) * 0.1).astype("float32")
    rb.execute("UPDATE article_emb_e5 SET embedding=%s WHERE chunk_id=%s", (_unit(2, 384), c1))
    rb.execute("UPDATE article_emb_e5 SET embedding=%s WHERE chunk_id=%s", (near, c2))
    res = article_search.vector(rb, q, "article_emb_e5")
    ids = [a for a, _ in res]
    assert len(ids) == len(set(ids)) and ids[0] == aid
    expect = float(near @ q / (np.linalg.norm(near) * np.linalg.norm(q)))
    assert abs(res[0][1] - expect) < 1e-4   # scored by the best chunk, not the worse one


def test_m3g_only_compares_vectors_of_the_same_model(rb):
    rb.execute("DELETE FROM article_emb_gemini")   # rolled back at the end of the test
    cids = [r[0] for r in rb.execute("SELECT chunk_id FROM article_chunks ORDER BY chunk_id LIMIT 2").fetchall()]
    rb.execute("INSERT INTO article_emb_gemini(chunk_id, model, embedding) VALUES (%s,'model-a',%s)", (cids[0], _unit(0)))
    rb.execute("INSERT INTO article_emb_gemini(chunk_id, model, embedding) VALUES (%s,'model-b',%s)", (cids[1], _unit(0)))
    a = article_search.vector(rb, _unit(0), "article_emb_gemini", "model-a")
    b = article_search.vector(rb, _unit(0), "article_emb_gemini", "model-b")
    assert len(a) == 1 and len(b) == 1 and a[0][0] != b[0][0]
    assert article_search.vector(rb, _unit(0), "article_emb_gemini", "model-c") == []


def test_cache_skips_only_chunks_with_same_model(rb):
    from app.build_embeddings import _missing
    rb.execute("DELETE FROM article_emb_gemini")   # rolled back at the end of the test
    cur = rb.cursor()
    total = len(_missing(cur, "article_emb_gemini", "model-a"))
    cid = rb.execute("SELECT chunk_id FROM article_chunks ORDER BY chunk_id LIMIT 1").fetchone()[0]
    rb.execute("INSERT INTO article_emb_gemini(chunk_id, model, embedding) VALUES (%s,'model-a',%s)", (cid, _unit(0)))
    assert len(_missing(cur, "article_emb_gemini", "model-a")) == total - 1
    assert len(_missing(cur, "article_emb_gemini", "model-b")) == total   # other model: still missing
