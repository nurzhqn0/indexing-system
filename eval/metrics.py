"""Pure metric functions for the S6 evaluation (tested in backend/tests/test_eval_metrics.py)."""
import itertools
import math
import random
from collections import Counter


def dcg(gains: list[float]) -> float:
    return sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(gains))


def ndcg_at_k(ranked: list, rels: dict, k: int = 10) -> float:
    """Graded nDCG@k with gain 2^rel - 1. `rels`: {doc: grade}; unjudged docs count as 0."""
    ideal = sorted((g for g in rels.values() if g > 0), reverse=True)[:k]
    if not ideal:
        return 0.0
    return dcg([rels.get(d, 0) for d in ranked[:k]]) / dcg(ideal)


def mrr_at_k(ranked: list, relevant: set, k: int = 10) -> float:
    for i, d in enumerate(ranked[:k], 1):
        if d in relevant:
            return 1.0 / i
    return 0.0


def recall_at_k(ranked: list, relevant: set, k: int) -> float:
    """Share of the relevant documents found in the top k (capped at k relevant so the maximum is 1)."""
    if not relevant:
        return 0.0
    return len(set(ranked[:k]) & relevant) / min(len(relevant), k)


def paired_randomization(a: list[float], b: list[float], permutations: int = 10000, seed: int = 12345) -> dict:
    """Two-sided paired sign-flip randomization test on the mean difference a - b.
    Exact enumeration when 2^n <= permutations, otherwise Monte Carlo with (hits + 1) / (N + 1)."""
    d = [x - y for x, y in zip(a, b)]
    n = len(d)
    obs = abs(sum(d)) / n if n else 0.0
    eps = 1e-12
    if n == 0:
        return {"n": 0, "mean_diff": 0.0, "p": 1.0, "method": "empty"}
    if 2 ** n <= permutations:
        hits = sum(abs(sum(s * x for s, x in zip(signs, d))) / n >= obs - eps
                   for signs in itertools.product((1, -1), repeat=n))
        return {"n": n, "mean_diff": sum(d) / n, "p": hits / 2 ** n, "method": "exact"}
    rng = random.Random(seed)
    hits = 0
    for _ in range(permutations):
        if abs(sum(x if rng.random() < 0.5 else -x for x in d)) / n >= obs - eps:
            hits += 1
    return {"n": n, "mean_diff": sum(d) / n, "p": (hits + 1) / (permutations + 1), "method": f"monte_carlo_{permutations}"}


def holm(pvals: list[float]) -> list[float]:
    """Holm-Bonferroni adjusted p-values, in the input order."""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adj, running = [0.0] * m, 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvals[i]))
        adj[i] = running
    return adj


def cohen_kappa(x: list, y: list) -> float:
    """Unweighted Cohen's kappa for two raters over any categories."""
    n = len(x)
    if n == 0:
        return float("nan")
    po = sum(a == b for a, b in zip(x, y)) / n
    cx, cy = Counter(x), Counter(y)
    pe = sum(cx[c] * cy[c] for c in set(cx) | set(cy)) / n ** 2
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def weighted_kappa(x: list[int], y: list[int], categories: list[int] | None = None, weights: str = "linear") -> float:
    """Weighted Cohen's kappa for ordinal ratings (linear or quadratic disagreement weights)."""
    n = len(x)
    if n == 0:
        return float("nan")
    cats = sorted(categories if categories is not None else set(x) | set(y))
    span = max(len(cats) - 1, 1)

    def w(a, b):
        dist = abs(cats.index(a) - cats.index(b)) / span
        return dist if weights == "linear" else dist ** 2

    cx, cy = Counter(x), Counter(y)
    obs = sum(w(a, b) for a, b in zip(x, y)) / n
    exp = sum(w(a, b) * cx[a] * cy[b] for a in cats for b in cats) / n ** 2
    return 1.0 if exp == 0 else 1 - obs / exp


def prf(tp: float, fp: float, fn: float) -> dict:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 4), "recall": round(r, 4),
            "f1": round(2 * p * r / (p + r), 4) if p + r else 0.0}
