"""Hybrid retrieval: vector + lexical + reciprocal rank fusion + rerank (Task 5)."""
import math
import os
from functools import lru_cache
from backend.core import retrieve as lexical_retrieve, words


@lru_cache(maxsize=2)
def _load_cross_encoder(model_name: str):
    from sentence_transformers import CrossEncoder
    return CrossEncoder(model_name)


def cosine(a: list[float], b: list[float]) -> float:
    if len(a) != len(b):
        raise ValueError("embedding dimensions differ")
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / (na * nb) if na and nb else 0.0


def vector_retrieve(query_vec, records, k=8):
    scored = [dict(r, score=cosine(query_vec, r["embedding"])) for r in records if r.get("embedding")]
    return sorted([r for r in scored if r["score"] > 0], key=lambda r: r["score"], reverse=True)[:k]


def rrf(rankings: list[list[dict]], k: int = 60, key: str = "chunk_id") -> list[dict]:
    """Reciprocal rank fusion over several ranked lists."""
    scores, items = {}, {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, 1):
            scores[item[key]] = scores.get(item[key], 0.0) + 1.0 / (k + rank)
            items.setdefault(item[key], item)
    return [dict(items[i], rrf=s) for i, s in sorted(scores.items(), key=lambda kv: kv[1], reverse=True)]


def rerank(query: str, candidates: list[dict], top_k: int = 8, cross_encoder=None) -> list[dict]:
    """Use a configured cross-encoder when available, otherwise lexical overlap."""
    model = cross_encoder
    model_name = os.getenv("NEUROFLOW_RERANKER_MODEL")
    if model is None and model_name:
        try:
            model = _load_cross_encoder(model_name)
        except ImportError:
            model = None
    if model is not None and candidates:
        pairs = [(query, c["text"]) for c in candidates]
        scores = model.predict(pairs)
        return [dict(candidates[i], rerank_score=float(scores[i]))
                for i in sorted(range(len(candidates)), key=lambda i: float(scores[i]), reverse=True)[:top_k]]
    q = set(words(query))
    def overlap(c):
        t = set(words(c["text"]))
        return len(q & t) / (len(q) or 1)
    return sorted(candidates, key=lambda c: (overlap(c), c.get("rrf", 0)), reverse=True)[:top_k]


def hybrid_retrieve(query, records, query_vec=None, top_k=8, use_rerank=True):
    lists = [lexical_retrieve(query, records, top_k * 3)]
    if query_vec is not None:
        lists.append(vector_retrieve(query_vec, records, top_k * 3))
    fused = rrf(lists)
    return rerank(query, fused, top_k) if use_rerank else fused[:top_k]
