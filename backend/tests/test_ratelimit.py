"""Rate limiter: per-client daily caps, global daily cap on the costly bucket, 429 + Retry-After."""
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.ratelimit import Limits, RateLimiter


def make_client(limits, clock):
    rl = RateLimiter(limits, clock=lambda: clock[0])
    app = FastAPI(dependencies=[Depends(rl)])

    @app.get("/api/search")
    def read():
        return {"ok": 1}

    @app.post("/api/ask")
    def ask():
        return {"ok": 1}

    @app.get("/health")
    def health():
        return {"ok": 1}

    return TestClient(app)


def hit(c, path="/api/search", ip="1.1.1.1", method="get"):
    return getattr(c, method)(path, headers={"X-Forwarded-For": ip})


def test_per_client_cap_then_429_with_retry_after():
    clock = [1_000_000.0]
    c = make_client(Limits(read_per_day=3, ask_per_day=2, ask_global_per_day=100), clock)
    assert [hit(c).status_code for _ in range(3)] == [200, 200, 200]
    r = hit(c)
    assert r.status_code == 429
    assert int(r.headers["Retry-After"]) > 0
    assert hit(c, ip="2.2.2.2").status_code == 200  # other client unaffected


def test_ask_has_own_tighter_bucket():
    clock = [1_000_000.0]
    c = make_client(Limits(read_per_day=50, ask_per_day=2, ask_global_per_day=100), clock)
    assert [hit(c, "/api/ask", method="post").status_code for _ in range(3)] == [200, 200, 429]
    assert hit(c).status_code == 200  # reads still fine


def test_global_ask_cap_applies_across_clients():
    clock = [1_000_000.0]
    c = make_client(Limits(read_per_day=50, ask_per_day=10, ask_global_per_day=3), clock)
    codes = [hit(c, "/api/ask", ip=f"9.9.9.{i}", method="post").status_code for i in range(4)]
    assert codes == [200, 200, 200, 429]


def test_counters_reset_next_utc_day():
    clock = [1_000_000.0]
    c = make_client(Limits(read_per_day=1, ask_per_day=1, ask_global_per_day=1), clock)
    assert hit(c).status_code == 200
    assert hit(c).status_code == 429
    clock[0] += 86_400
    assert hit(c).status_code == 200


def test_health_is_exempt():
    clock = [1_000_000.0]
    c = make_client(Limits(read_per_day=0, ask_per_day=0, ask_global_per_day=0), clock)
    assert hit(c, "/health").status_code == 200


def test_rejected_request_does_not_burn_global_budget():
    clock = [1_000_000.0]
    c = make_client(Limits(read_per_day=50, ask_per_day=1, ask_global_per_day=2), clock)
    assert hit(c, "/api/ask", ip="1.1.1.1", method="post").status_code == 200
    assert hit(c, "/api/ask", ip="1.1.1.1", method="post").status_code == 429  # per-client reject
    assert hit(c, "/api/ask", ip="2.2.2.2", method="post").status_code == 200  # global still has room
