"""Polite HTTP client (port of integration/enrichment/src/http.js): one request at a time,
>= 3 s between request starts, 35 s timeout, 2 retries, JSONL log with a SHA-256 per body."""
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

MIN_DELAY_S = 3.0
TIMEOUT_S = 35.0
RETRIES = 2
ROOT = Path(__file__).resolve().parents[3]
LOG_PATH = ROOT / "data" / "harvest_requests.log"
USER_AGENT = "registry-harvest/0.1 (diploma project, low-rate)"


class PoliteClient:
    def __init__(self, log_path=LOG_PATH, delay_s=MIN_DELAY_S, client=None, sleep=time.sleep,
                 clock=time.monotonic):
        self.log_path = Path(log_path) if log_path else None
        self.delay_s = max(MIN_DELAY_S, delay_s)
        self.client = client or httpx.Client(timeout=TIMEOUT_S, follow_redirects=True,
                                             headers={"User-Agent": USER_AGENT})
        self._sleep, self._clock = sleep, clock
        self._last_start = None

    def _pace(self):
        if self._last_start is not None:
            wait = self._last_start + self.delay_s - self._clock()
            if wait > 0:
                self._sleep(wait)
        self._last_start = self._clock()

    def _log(self, entry: dict):
        if not self.log_path:
            return
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def get_bytes(self, url: str) -> bytes:
        last = None
        for attempt in range(RETRIES + 1):
            self._pace()
            started = datetime.now(timezone.utc).isoformat()
            try:
                res = self.client.get(url)
                body = res.content
                self._log({"url": url, "startedAt": started, "status": res.status_code,
                           "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
                           "attempt": attempt})
                res.raise_for_status()
                if not body.strip():  # some OJS servers answer 200 with an empty body under load
                    raise RuntimeError("empty response body")
                return body
            except Exception as err:  # noqa: BLE001 - logged, retried, then re-raised
                last = err
                self._log({"url": url, "startedAt": started, "error": str(err), "attempt": attempt})
        raise last
