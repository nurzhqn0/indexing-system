"""DIP-38: CPU query-encoding latency, load time and memory per embedding model."""
import json
import platform
import resource
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.embed import encode, get_model  # noqa: E402

HERE = Path(__file__).parent


def measure(model):
    qs = [json.loads(l)["q"] for l in (HERE / "queries_pilot.jsonl").read_text().splitlines()]
    t0 = time.perf_counter()
    get_model(model)
    load_s = time.perf_counter() - t0
    encode(model, ["warm up"], "query")
    lat = []
    for _ in range(5):
        for q in qs:
            t = time.perf_counter()
            encode(model, [q], "query")
            lat.append((time.perf_counter() - t) * 1000)
    rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6  # bytes on macOS
    return {"model": model, "load_s": round(load_s, 2), "p50_ms": round(float(np.percentile(lat, 50)), 1),
            "p95_ms": round(float(np.percentile(lat, 95)), 1), "peak_rss_mb": round(rss_mb)}


if __name__ == "__main__":
    out = {"machine": f"{platform.machine()} {platform.system()} {platform.python_version()}",
           "chip": subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip(),
           "note": "single query, batch 1, CPU, warm; each model measured in its own process",
           "result": measure(sys.argv[1])}
    p = HERE / "results" / f"{time.strftime('%Y-%m-%d')}_latency_{sys.argv[1]}.json"
    p.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
