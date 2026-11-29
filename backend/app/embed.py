"""Embedding wrapper. multilingual-e5 needs 'query: ' / 'passage: ' prefixes (Wang et al., 2024)."""
import hashlib
from functools import lru_cache

import numpy as np

MODELS = {"e5-small": "intfloat/multilingual-e5-small", "e5-base": "intfloat/multilingual-e5-base"}


@lru_cache(maxsize=2)
def get_model(name: str):
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODELS[name], device="cpu")


def encode(name: str, texts: list[str], kind: str) -> np.ndarray:
    prefix = "query: " if kind == "query" else "passage: "
    return get_model(name).encode([prefix + t for t in texts], normalize_embeddings=True, batch_size=32)


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]
