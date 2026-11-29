"""Gemini embeddings over REST (httpx). The key is read from GEMINI_API_KEY (env or repo-root .env)."""
import math
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import numpy as np

BASE = "https://generativelanguage.googleapis.com/v1beta"
DIMS = 768
BATCH = 100
DOC_PREFIX = "title: none | text: "
QUERY_PREFIX = "task: search result | query: "
_ENV = Path(__file__).resolve().parents[2] / ".env"
_mode = {"value": "taskType"}  # switches to "prefix" if the model rejects taskType


_env_loaded = False


def load_env(path: Path = _ENV):
    """Tiny .env loader: KEY=VALUE lines. The project .env wins over the shell
    environment, because a stale GEMINI_API_KEY exported in a shell profile
    otherwise silently shadows the project key (seen on 2026-11-11).
    Runs once per process, so later monkeypatched env values are kept.
    Tests set INDEXING_NO_DOTENV=1 (tests/conftest.py) and never read .env."""
    global _env_loaded
    if _env_loaded or os.environ.get("INDEXING_NO_DOTENV") or not path.exists():
        return
    _env_loaded = True
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ[k.strip()] = v.strip().strip("'\"")


def model_name() -> str:
    load_env()
    return os.environ.get("GEMINI_EMBED_MODEL", "gemini-embedding-2")


def mode() -> str:
    return _mode["value"]


class GeminiError(RuntimeError):
    pass


def _redact(msg: str, key: str) -> str:
    return msg.replace(key, "***") if key else msg


_clients: dict = {}  # api key -> shared httpx.Client (never used when a test passes its own transport)
_pool = ThreadPoolExecutor(max_workers=8)
QUERY_DEADLINE = 2.0


def _client(timeout: float = 60.0, transport=None) -> httpx.Client:
    load_env()
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        raise GeminiError("GEMINI_API_KEY is not set")
    if transport is not None:
        return httpx.Client(timeout=timeout, transport=transport, headers={"x-goog-api-key": key})
    if key not in _clients:
        _clients[key] = httpx.Client(timeout=timeout, headers={"x-goog-api-key": key})
    return _clients[key]


def _retry_after(r) -> float | None:
    try:
        v = float(r.headers.get("Retry-After", ""))
    except ValueError:
        return None
    return min(max(v, 0.0), 60.0) if math.isfinite(v) else None


def _post(client, url, body, retries=5, sleep=time.sleep, timeout=60.0):
    key = os.environ.get("GEMINI_API_KEY", "")
    for attempt in range(retries):
        try:
            r = client.post(url, json=body, timeout=timeout)
        except httpx.HTTPError as e:
            if attempt == retries - 1:
                raise GeminiError(_redact(f"request failed: {type(e).__name__}", key)) from None
            sleep(2 ** attempt)
            continue
        if r.status_code == 429 or r.status_code >= 500:
            if attempt == retries - 1:
                raise GeminiError(f"HTTP {r.status_code} after {retries} tries")
            wait = _retry_after(r) if r.status_code == 429 else None
            sleep(wait if wait is not None else 2 ** attempt)
            continue
        return r
    raise GeminiError("unreachable")


def _normalize(vecs) -> np.ndarray:
    a = np.asarray(vecs, dtype=np.float32)[:, :DIMS]
    if a.shape[1] != DIMS:
        raise GeminiError(f"expected {DIMS} dims, got {a.shape[1]}")
    return a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12)


def _rejects_task_type(r) -> bool:
    t = r.text.lower()
    return r.status_code == 400 and ("tasktype" in t or "task_type" in t)


def _request(model, text, task, use_task):
    req = {"model": f"models/{model}", "outputDimensionality": DIMS}
    if use_task:
        req["taskType"] = task
        req["content"] = {"parts": [{"text": text}]}
    else:
        prefix = DOC_PREFIX if task == "RETRIEVAL_DOCUMENT" else QUERY_PREFIX
        req["content"] = {"parts": [{"text": prefix + text}]}
    return req


def _batch(client, model, texts, task, sleep=time.sleep):
    """One batchEmbedContents call. NOTE: if the API silently ignores taskType (no error), that cannot be
    detected here; the reported mode would then say taskType although the vectors are untyped."""
    url = f"{BASE}/models/{model}:batchEmbedContents"
    use_task = _mode["value"] == "taskType"
    r = _post(client, url, {"requests": [_request(model, t, task, use_task) for t in texts]}, sleep=sleep)
    if use_task and _rejects_task_type(r):
        _mode["value"] = "prefix"
        return _batch(client, model, texts, task, sleep)
    if r.status_code != 200:
        key = os.environ.get("GEMINI_API_KEY", "")
        raise GeminiError(_redact(f"HTTP {r.status_code}: {r.text[:300]}", key))
    vals = [e["values"] for e in r.json().get("embeddings", [])]
    if len(vals) != len(texts):
        raise GeminiError(f"expected {len(texts)} embeddings, got {len(vals)}")
    return vals


def embed_documents(texts: list[str], transport=None, sleep=time.sleep, on_batch=None) -> np.ndarray:
    """Embed in batches of <=100. on_batch(start_index, vectors) is called after each batch so callers can
    persist progress; a failure on batch k leaves batches 1..k-1 saved."""
    model = model_name()
    out = []
    c = _client(transport=transport)
    for i in range(0, len(texts), BATCH):
        vecs = _normalize(_batch(c, model, texts[i:i + BATCH], "RETRIEVAL_DOCUMENT", sleep))
        if on_batch:
            on_batch(i, vecs)
        out.append(vecs)
    return np.concatenate(out) if out else np.zeros((0, DIMS), dtype=np.float32)


def _query_once(text, transport):
    c = _client(timeout=QUERY_DEADLINE, transport=transport)
    model = model_name()
    use_task = _mode["value"] == "taskType"
    r = c.post(f"{BASE}/models/{model}:batchEmbedContents", timeout=QUERY_DEADLINE,
               json={"requests": [_request(model, text, "RETRIEVAL_QUERY", use_task)]})
    if use_task and _rejects_task_type(r):
        _mode["value"] = "prefix"   # remembered for the next call; no second request on the query path
        return None
    if r.status_code != 200:
        return None
    return _normalize([r.json()["embeddings"][0]["values"]])[0]


def embed_query(text: str, transport=None) -> "np.ndarray | None":
    """One query vector, or None on any failure. Hard 2 s wall-clock deadline, a single request, no retries."""
    fut = _pool.submit(_query_once, text, transport)
    try:
        return fut.result(timeout=QUERY_DEADLINE)
    except Exception:
        fut.cancel()
        return None


def list_models(transport=None) -> list[dict]:
    """Embedding-capable models (supportedGenerationMethods contains embedContent/batchEmbedContents)."""
    out, token = [], None
    c = _client(transport=transport)
    while True:
        r = c.get(f"{BASE}/models", timeout=60.0, params={"pageSize": 100, **({"pageToken": token} if token else {})})
        if r.status_code != 200:
            raise GeminiError(_redact(f"HTTP {r.status_code} listing models: {r.text[:300]}", os.environ.get("GEMINI_API_KEY", "")))
        d = r.json()
        for m in d.get("models", []):
            if any("embed" in g.lower() for g in m.get("supportedGenerationMethods", [])):
                out.append({"name": m["name"].removeprefix("models/"), "methods": m["supportedGenerationMethods"]})
        token = d.get("nextPageToken")
        if not token:
            return out


def ensure_model(transport=None):
    name = model_name()
    names = [m["name"] for m in list_models(transport)]
    if name not in names:
        raise GeminiError(f"model '{name}' is not listed; available embedding models: {', '.join(names)}")


if __name__ == "__main__":
    if "--list-models" in sys.argv:
        for m in list_models():
            print(m["name"], m["methods"])
    else:
        print("usage: python -m app.gemini --list-models")
