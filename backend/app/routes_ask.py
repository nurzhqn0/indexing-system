"""POST /api/ask: RAG answer with checked citations."""
import time

import httpx
import psycopg
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app import rag
from app.gemini import GeminiError
from app.routes_articles import DSN

router = APIRouter()


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)


@router.post("/api/ask")
def ask(req: AskRequest):
    question = req.question.strip()
    if len(question) < 3:
        raise HTTPException(422, "question must be 3-500 characters")
    t0 = time.perf_counter()
    try:
        rag.require_key()  # fail fast: no retrieval work without a key
        with psycopg.connect(DSN) as conn:
            res = rag.ask(conn, question)
    except (GeminiError, RuntimeError, TypeError, httpx.HTTPError) as e:
        msg = str(e) if isinstance(e, GeminiError) else f"LLM client error ({type(e).__name__})"
        rag.log_ask(question, "no_key" if "GEMINI_API_KEY" in msg else "llm_error",
                    {"latency_ms": round((time.perf_counter() - t0) * 1000)}, msg)
        raise HTTPException(503, f"LLM unavailable: {msg}. Retrieval still works on /api/articles/search.")
    rag.log_ask(question, "ok", res)
    return res
