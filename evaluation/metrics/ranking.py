"""Ranking metrics: precision@k, recall@k, nDCG@k (Task 7)."""
import math


def precision_at_k(ranked, relevant, k=5):
    if k < 1:
        raise ValueError("k must be positive")
    rel = set(relevant)
    return sum(x in rel for x in ranked[:k]) / k


def recall_at_k(ranked, relevant, k=5):
    if k < 1:
        raise ValueError("k must be positive")
    rel = set(relevant)
    return sum(x in rel for x in ranked[:k]) / len(rel) if rel else 0.0


def ndcg_at_k(ranked, relevant, k=5):
    if k < 1:
        raise ValueError("k must be positive")
    rel = set(relevant)
    dcg = sum(1 / math.log2(i + 1) for i, x in enumerate(ranked[:k], 1) if x in rel)
    ideal = sum(1 / math.log2(i + 1) for i in range(1, min(len(rel), k) + 1))
    return dcg / ideal if ideal else 0.0
