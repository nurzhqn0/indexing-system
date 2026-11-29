"""Pilot evaluation (development part only; REPORT 9.2-9.5).
Metrics: Recall@1/5/10, MRR@10 per system, per query type, per language; paired bootstrap
(1,000 resamples, fixed seed) of H1 minus the best single method; latency of H1 (warm)."""
import hashlib
import json
import platform
import sys
import time
from importlib.metadata import version
from pathlib import Path

import numpy as np
import psycopg
from pgvector.psycopg import register_vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.embed import encode, get_model  # noqa: E402
from app.search import run_all, rrf  # noqa: E402

DSN = "postgresql://registry:registry@localhost:5433/registry"
HERE = Path(__file__).parent
SYSTEMS = ["B0", "M1", "M2", "M3", "H1", "H3", "H4"]
SEED, BOOT = 12345, 1000


def rr_at10(ranked, targets):
    for i, (jid, _) in enumerate(ranked[:10], start=1):
        if jid in targets:
            return 1.0 / i
    return 0.0


def hit_at(ranked, targets, k):
    return float(any(jid in targets for jid, _ in ranked[:k]))


def main(model="e5-small"):
    qs = [json.loads(l) for l in (HERE / "queries_pilot.jsonl").read_text().splitlines()]
    qhash = hashlib.sha256((HERE / "queries_pilot.jsonl").read_bytes()).hexdigest()
    conn = psycopg.connect(DSN)
    register_vector(conn)
    reg = conn.execute("SELECT checksum, record_count FROM import_versions ORDER BY version_id DESC LIMIT 1").fetchone()
    qvecs = encode(model, [q["q"] for q in qs], "query")
    runs = [run_all(conn, q["q"], model, qvec=qvecs[i]) for i, q in enumerate(qs)]
    for k in (10, 30, 60, 100):
        for i, q in enumerate(qs):
            runs[i][f"H1_k{k}"] = rrf([runs[i]["M1"], runs[i]["M2"], runs[i]["M3"]], k)
    names = SYSTEMS + [f"H1_k{k}" for k in (10, 30, 60, 100)]
    T = [set(q["targets"]) for q in qs]
    M = {s: {"rr": np.array([rr_at10(runs[i][s], T[i]) for i in range(len(qs))]),
             **{f"r{k}": np.array([hit_at(runs[i][s], T[i], k) for i in range(len(qs))]) for k in (1, 5, 10)}}
         for s in names}

    def summ(idx):
        return {s: {"MRR@10": round(float(M[s]["rr"][idx].mean()), 3),
                    **{f"Recall@{k}": round(float(M[s][f"r{k}"][idx].mean()), 3) for k in (1, 5, 10)}} for s in names}

    allidx = np.arange(len(qs))
    res = {"overall": summ(allidx), "by_type": {}, "by_lang": {}}
    for t in sorted({q["type"] for q in qs}):
        idx = np.array([i for i, q in enumerate(qs) if q["type"] == t])
        res["by_type"][t] = {"n": len(idx), **summ(idx)}
    for l in sorted({q["lang"] for q in qs}):
        idx = np.array([i for i, q in enumerate(qs) if q["lang"] == l])
        res["by_lang"][l] = {"n": len(idx), **summ(idx)}

    singles = ["M1", "M2", "M3"]
    best = max(singles, key=lambda s: M[s]["rr"].mean())
    diff = M["H1"]["rr"] - M[best]["rr"]
    rng = np.random.default_rng(SEED)
    boots = np.array([diff[rng.integers(0, len(diff), len(diff))].mean() for _ in range(BOOT)])
    res["hs1_pilot"] = {"best_single": best, "MRR_H1": round(float(M["H1"]["rr"].mean()), 3),
                        "MRR_best_single": round(float(M[best]["rr"].mean()), 3),
                        "diff": round(float(diff.mean()), 3),
                        "ci95": [round(float(np.percentile(boots, 2.5)), 3), round(float(np.percentile(boots, 97.5)), 3)],
                        "criterion": ">= +0.05 with CI excluding 0"}
    typo_idx = np.array([i for i, q in enumerate(qs) if q["type"] == "typo"])
    res["hs2_pilot"] = {"Recall@5_overall_H1": round(float(M["H1"]["r5"].mean()), 3),
                        "Recall@5_typo_H1": round(float(M["H1"]["r5"][typo_idx].mean()), 3),
                        "criterion": ">=0.95 overall, >=0.90 on typo"}
    # failures: queries where H1 does not return a target in top 5
    res["h1_failures_top5"] = [{"id": q["id"], "type": q["type"], "q": q["q"][:80], "targets": q["targets"],
                                "h1_top3": [j for j, _ in runs[i]["H1"][:3]]}
                               for i, q in enumerate(qs) if not M["H1"]["r5"][i]]
    # latency of H1 incl. query embedding, warm, in-process (no HTTP)
    get_model(model)
    run_all(conn, "warm up", model)
    lat = []
    for _ in range(5):
        for q in qs:
            t0 = time.perf_counter()
            qv = encode(model, [q["q"]], "query")[0]
            run_all(conn, q["q"], model, qvec=qv)
            lat.append((time.perf_counter() - t0) * 1000)
    res["hs3_pilot"] = {"scope": "in-process, warm, includes query embedding on CPU, excludes HTTP; 100 queries x 5",
                        "p50_ms": round(float(np.percentile(lat, 50)), 1), "p95_ms": round(float(np.percentile(lat, 95)), 1),
                        "criterion": "p95 <= 300 ms"}
    res["meta"] = {"date": time.strftime("%Y-%m-%d %H:%M"), "split": "development (pilot, 100 queries; test part untouched)",
                   "n_queries": len(qs), "query_set_sha256": qhash[:16], "registry_sha256": reg[0][:16],
                   "registry_rows": reg[1], "embedding_model": model, "seed_bootstrap": SEED, "bootstrap_resamples": BOOT,
                   "python": platform.python_version(), "machine": platform.machine() + " " + platform.system(),
                   "versions": {p: version(p) for p in ("numpy", "psycopg", "sentence-transformers", "pgvector", "torch")}}
    out = HERE / "results" / f"{time.strftime('%Y-%m-%d')}_pilot_{model}.json"
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print("wrote", out)
    print(json.dumps({k: res[k] for k in ("hs1_pilot", "hs2_pilot", "hs3_pilot")}, ensure_ascii=False, indent=1))
    print("overall:", json.dumps({s: res["overall"][s] for s in SYSTEMS}, indent=0))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "e5-small")
