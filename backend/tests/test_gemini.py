"""Gemini client against a mocked httpx transport; no network."""
import json
import threading

import httpx
import numpy as np
import pytest

from app import gemini

KEY = "sk-secret-test-key"


@pytest.fixture(autouse=True)
def env(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", KEY)
    monkeypatch.setenv("GEMINI_EMBED_MODEL", "gemini-embedding-2-preview")
    monkeypatch.setitem(gemini._mode, "value", "taskType")
    monkeypatch.setattr(gemini.time, "sleep", lambda s: None)


def fake_vec(i, dims=gemini.DIMS + 100):
    v = np.zeros(dims)
    v[i % dims] = 3.0
    return v.tolist()


def ok(request):
    reqs = json.loads(request.content)["requests"]
    return httpx.Response(200, json={"embeddings": [{"values": fake_vec(i)} for i in range(len(reqs))]})


def test_batching_and_normalization():
    calls = []

    def handler(request):
        calls.append(len(json.loads(request.content)["requests"]))
        return ok(request)

    out = gemini.embed_documents([f"t{i}" for i in range(250)], transport=httpx.MockTransport(handler), sleep=lambda s: None)
    assert calls == [100, 100, 50]
    assert out.shape == (250, gemini.DIMS)
    assert np.allclose(np.linalg.norm(out, axis=1), 1.0)


def test_request_shape_and_key_in_header_only():
    seen = {}

    def handler(request):
        seen["url"], seen["key"], seen["body"] = str(request.url), request.headers["x-goog-api-key"], json.loads(request.content)
        return ok(request)

    gemini.embed_documents(["hello"], transport=httpx.MockTransport(handler))
    r = seen["body"]["requests"][0]
    assert KEY not in seen["url"] and seen["key"] == KEY
    assert r["taskType"] == "RETRIEVAL_DOCUMENT" and r["outputDimensionality"] == gemini.DIMS


def test_retry_on_429():
    n = {"c": 0}

    def handler(request):
        n["c"] += 1
        return httpx.Response(429, text="slow down") if n["c"] < 3 else ok(request)

    out = gemini.embed_documents(["x"], transport=httpx.MockTransport(handler), sleep=lambda s: None)
    assert n["c"] == 3 and out.shape == (1, gemini.DIMS)


def test_retry_gives_up_after_five():
    n = {"c": 0}

    def handler(request):
        n["c"] += 1
        return httpx.Response(503)

    with pytest.raises(gemini.GeminiError):
        gemini.embed_documents(["x"], transport=httpx.MockTransport(handler), sleep=lambda s: None)
    assert n["c"] == 5


def test_key_redacted_in_errors():
    handler = lambda request: httpx.Response(400, text=f"bad key {KEY}")
    with pytest.raises(gemini.GeminiError) as e:
        gemini.embed_documents(["x"], transport=httpx.MockTransport(handler))
    assert KEY not in str(e.value) and "***" in str(e.value)


def test_too_few_dims_rejected():
    handler = lambda request: httpx.Response(200, json={"embeddings": [{"values": fake_vec(0, 100)}]})
    with pytest.raises(gemini.GeminiError):
        gemini.embed_documents(["x"], transport=httpx.MockTransport(handler))


@pytest.mark.parametrize("word", ["taskType", "task_type"])
def test_fallback_to_prefixes_when_task_type_rejected(word):
    bodies = []

    def handler(request):
        body = json.loads(request.content)
        bodies.append(body)
        if "taskType" in body["requests"][0]:
            return httpx.Response(400, text=f"Invalid argument: {word} is not supported")
        return ok(request)

    out = gemini.embed_documents(["abc"], transport=httpx.MockTransport(handler))
    assert gemini.mode() == "prefix" and out.shape == (1, gemini.DIMS)
    assert bodies[-1]["requests"][0]["content"]["parts"][0]["text"] == "title: none | text: abc"
    q = gemini.embed_query("find", transport=httpx.MockTransport(handler))
    assert q is not None and bodies[-1]["requests"][0]["content"]["parts"][0]["text"] == "task: search result | query: find"


def test_query_path_makes_one_request_and_caches_detected_mode():
    n = {"c": 0}

    def handler(request):
        n["c"] += 1
        if "taskType" in json.loads(request.content)["requests"][0]:
            return httpx.Response(400, text="taskType unsupported")
        return ok(request)

    t = httpx.MockTransport(handler)
    assert gemini.embed_query("x", transport=t) is None and n["c"] == 1   # no second request on the query path
    assert gemini.mode() == "prefix"
    assert gemini.embed_query("x", transport=t) is not None and n["c"] == 2


def test_query_wall_clock_deadline(monkeypatch):
    import time as _t
    monkeypatch.setattr(gemini, "QUERY_DEADLINE", 0.2)

    def slow(request):
        threading.Event().wait(1.0)   # time.sleep is patched out by the autouse fixture
        return ok(request)

    t0 = _t.time()
    assert gemini.embed_query("x", transport=httpx.MockTransport(slow)) is None
    assert _t.time() - t0 < 0.8


def test_retry_after_honoured():
    waits, n = [], {"c": 0}

    def handler(request):
        n["c"] += 1
        return httpx.Response(429, headers={"Retry-After": "7"}) if n["c"] == 1 else ok(request)

    gemini.embed_documents(["x"], transport=httpx.MockTransport(handler), sleep=waits.append)
    assert waits == [7.0]


def test_response_count_mismatch_raises():
    handler = lambda request: httpx.Response(200, json={"embeddings": [{"values": fake_vec(0)}]})
    with pytest.raises(gemini.GeminiError, match="expected 2"):
        gemini.embed_documents(["a", "b"], transport=httpx.MockTransport(handler))


def test_on_batch_keeps_earlier_batches_when_a_later_one_fails():
    n, saved = {"c": 0}, []

    def handler(request):
        n["c"] += 1
        return ok(request) if n["c"] == 1 else httpx.Response(400, text="boom")

    with pytest.raises(gemini.GeminiError):
        gemini.embed_documents([f"t{i}" for i in range(150)], transport=httpx.MockTransport(handler),
                               on_batch=lambda start, v: saved.append((start, len(v))))
    assert saved == [(0, 100)]


def test_query_returns_none_on_failure():
    assert gemini.embed_query("x", transport=httpx.MockTransport(lambda r: httpx.Response(500))) is None


def test_query_returns_none_without_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    monkeypatch.setattr(gemini, "load_env", lambda *a: None)
    assert gemini.embed_query("x") is None


def test_list_models_and_ensure():
    body = {"models": [{"name": "models/gemini-embedding-2-preview", "supportedGenerationMethods": ["embedContent"]},
                       {"name": "models/gemini-2.0-flash", "supportedGenerationMethods": ["generateContent"]}]}
    t = httpx.MockTransport(lambda r: httpx.Response(200, json=body))
    assert [m["name"] for m in gemini.list_models(t)] == ["gemini-embedding-2-preview"]
    gemini.ensure_model(t)
    import os
    os.environ["GEMINI_EMBED_MODEL"] = "nope"
    with pytest.raises(gemini.GeminiError, match="not listed"):
        gemini.ensure_model(t)
