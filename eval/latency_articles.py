"""S4: end-to-end latency of hybrid H (e5 query encoding + Gemini query call + SQL + RRF), warm, 20 queries."""
import json
import os
import platform
import sys
import time
from pathlib import Path

import numpy as np
import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app import article_search, gemini  # noqa: E402

HERE = Path(__file__).parent
DSN = os.environ.get("DATABASE_URL", "postgresql://registry:registry@localhost:5433/registry")
# Fixed article-style queries (en/ru/kk topics, an author name, a title fragment). Not eval queries.
QUERIES = [
    "neural network image classification", "machine learning for text analysis", "blockchain smart contracts",
    "numerical methods for differential equations", "Fourier series approximation", "cybersecurity intrusion detection",
    "нейронные сети", "обработка естественного языка", "информационная безопасность", "математическое моделирование",
    "распознавание образов", "алгоритмы сортировки",
    "жасанды интеллект", "машиналық оқыту", "деректер қорын жобалау", "ақпараттық жүйелер",
    "Jurakhonov", "Джурахонов", "quantum key distribution protocols", "Architecture for continuous knowledge extraction",
]


def main():
    allow = "--allow-degraded" in sys.argv
    gemini.load_env()
    lat, degraded = [], 0
    with psycopg.connect(DSN) as conn:
        article_search.search_articles(conn, "warm up", "H")  # loads e5, opens connection
        for q in QUERIES:
            t = time.perf_counter()
            _, reason, _ = article_search.search_articles(conn, q, "H")
            lat.append((time.perf_counter() - t) * 1000)
            degraded += reason is not None
    if degraded and not allow:
        print(f"{degraded}/{len(lat)} queries were degraded (Gemini query call failed or no Gemini vectors); "
              "refusing to write results. Fix the key/vectors or pass --allow-degraded.", file=sys.stderr)
        sys.exit(2)
    out = {"date": time.strftime("%Y-%m-%d_%H%M"), "machine": f"{platform.machine()} {platform.system()}",
           "note": "H end-to-end (e5 query encoding + Gemini query call + SQL + RRF), warm, in-process, the fixed QUERIES list in this script (not the eval queries); excludes HTTP",
           "n": len(lat), "degraded_queries": degraded, "valid_for_paper": degraded == 0, "gemini_mode": gemini.mode(), "model": gemini.model_name(),
           "p50_ms": round(float(np.percentile(lat, 50)), 1), "p95_ms": round(float(np.percentile(lat, 95)), 1)}
    (HERE / "results" / f"{out['date']}_latency_articles.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
