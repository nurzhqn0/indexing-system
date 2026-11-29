"""Daily usage caps for the public API.

In-process counters, so they assume one uvicorn process and reset on restart.
/api/ask calls Gemini, so it has a tight per-client cap and a global daily cap.
The global cap is the backstop against a client spoofing X-Forwarded-For.
"""
import os
import threading
import time
from dataclasses import dataclass

from fastapi import HTTPException, Request

DAY = 86_400


@dataclass(frozen=True)
class Limits:
    read_per_day: int = 1000
    ask_per_day: int = 20
    ask_global_per_day: int = 500

    @classmethod
    def from_env(cls):
        d = cls()
        return cls(
            read_per_day=int(os.environ.get("LIMIT_READ_PER_DAY", d.read_per_day)),
            ask_per_day=int(os.environ.get("LIMIT_ASK_PER_DAY", d.ask_per_day)),
            ask_global_per_day=int(os.environ.get("LIMIT_ASK_GLOBAL_PER_DAY", d.ask_global_per_day)),
        )


def client_key(request: Request) -> str:
    # Behind Vercel -> nginx, the first X-Forwarded-For entry is the visitor.
    xff = request.headers.get("x-forwarded-for", "")
    first = xff.split(",")[0].strip()
    return first or (request.client.host if request.client else "unknown")


class RateLimiter:
    def __init__(self, limits: Limits, clock=time.time):
        self.limits = limits
        self.clock = clock
        self._lock = threading.Lock()
        self._day = None
        self._counts: dict = {}

    def __call__(self, request: Request) -> None:
        path = request.url.path
        if path == "/health":
            return
        bucket = "ask" if path == "/api/ask" else "read"
        per_client = self.limits.ask_per_day if bucket == "ask" else self.limits.read_per_day
        key = (bucket, client_key(request))
        now = self.clock()
        day = int(now // DAY)
        with self._lock:
            if day != self._day:
                self._day, self._counts = day, {}
            over = self._counts.get(key, 0) >= per_client or (
                bucket == "ask" and self._counts.get(("ask", "*"), 0) >= self.limits.ask_global_per_day)
            if not over:
                self._counts[key] = self._counts.get(key, 0) + 1
                if bucket == "ask":
                    self._counts[("ask", "*")] = self._counts.get(("ask", "*"), 0) + 1
                return
        retry = int((day + 1) * DAY - now)
        raise HTTPException(429, "Daily request limit reached. Try again after 00:00 UTC.",
                            headers={"Retry-After": str(retry)})
