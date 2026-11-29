"""Shared helpers for the S6 scripts: paths, DB connection, query loading, query vectors, Gemini availability."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "eval"))

HERE = ROOT / "eval"
RESULTS = HERE / "results"
JUDGING = HERE / "judging"
QUERIES = HERE / "queries_articles.jsonl"
PENDING_GEMINI = "gemini_vectors_missing"


def sha256_file(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def label_source() -> str:
    """"ai_draft_llm" when the rater files were filled by the LLM judges (judging/llm_judges_meta.json), else "human"."""
    p = JUDGING / "llm_judges_meta.json"
    return json.loads(p.read_text(encoding="utf-8")).get("label_source", "human") if p.exists() else "human"


def load_queries(path: Path = QUERIES) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def connect():
    import psycopg
    from pgvector.psycopg import register_vector
    from app.build_authors import DSN
    conn = psycopg.connect(DSN)
    register_vector(conn)
    return conn


def stamp() -> str:
    """YYYY-MM-DD_HHMM for result file names."""
    import time
    return time.strftime("%Y-%m-%d_%H%M")


def gemini_vector_count(conn) -> int:
    """Gemini vectors stored for the configured embedding model."""
    from app import gemini
    return conn.execute("SELECT count(*) FROM article_emb_gemini WHERE model = %s", (gemini.model_name(),)).fetchone()[0]


def m1_and(conn, q):
    """Exploratory M1-and: same FTS fields and ranking as article_search M1 but all query tokens are required (AND)."""
    from app import article_search as A
    from app.normalize import normalize
    from app.search import TOP
    toks = [t for t in normalize(q).split() if t]
    return conn.execute(A.SQL_FTS, (" & ".join(toks), TOP)).fetchall() if toks else []


def run_all_systems(conn, q, qvec_e5, qvec_g):
    """All 9 primary systems plus the exploratory M1-and and H-and for one query."""
    from app.article_search import run_all_articles
    from app.search import RRF_K, TOP, rrf
    r = run_all_articles(conn, q, qvec_e5=qvec_e5, qvec_g=qvec_g)
    r["M1-and"] = m1_and(conn, q)
    r["H-and"] = rrf([r["M1-and"], r["M3e"], r["M3g"]], RRF_K)[:TOP]
    return r


def git_info() -> dict:
    import subprocess
    try:
        commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10, check=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", "backend", "eval"], capture_output=True, text=True, timeout=20).stdout.strip())
        return {"git_commit": commit, "working_tree_dirty_in_backend_eval": dirty}
    except Exception:
        return {"git_commit": "untracked"}


def ram_gb():
    import subprocess
    try:
        return round(int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True, timeout=5).stdout) / 2 ** 30, 1)
    except Exception:
        return None


def repro_info() -> dict:
    """Model ids and settings that make a run reproducible (read from the code, not typed)."""
    import os
    import re
    from app import article_search, gemini
    from app.embed import MODELS
    ef = re.search(r"hnsw\.ef_search\s*=\s*(\d+)", Path(article_search.__file__).read_text())
    gemini.load_env()
    return {**git_info(), "e5_checkpoint": MODELS["e5-small"], "gemini_embed_model": gemini.model_name(), "gemini_mode": gemini.mode(),
            "llm_model_env": os.environ.get("GEMINI_LLM_MODEL") or "auto (recorded per answer in the RAG results)",
            "hnsw_ef_search": int(ef.group(1)) if ef else None, "ram_gb": ram_gb()}


def query_vectors(conn, queries: list[dict], want_gemini: bool = True):
    """(e5 vectors list, gemini vectors list or None, pending reason or None). Computed once per model."""
    from app import gemini
    from app.embed import encode
    e5 = list(encode("e5-small", [q["q"] for q in queries], "query"))
    if not want_gemini:
        return e5, None, "not_requested"
    if gemini_vector_count(conn) == 0:
        return e5, None, PENDING_GEMINI
    g = [gemini.embed_query(q["q"]) for q in queries]
    if any(v is None for v in g):
        return e5, None, "gemini_query_embedding_failed"
    return e5, g, None
