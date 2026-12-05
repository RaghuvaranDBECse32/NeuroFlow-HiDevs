"""RAG evaluation metrics; metric values are computed from supplied cases."""
from evaluation.metrics.faithfulness import faithfulness
from evaluation.metrics.answer_relevance import answer_relevance
from evaluation.metrics.context_precision import context_precision
from evaluation.metrics.context_recall import context_recall


def hit_rate(ranked, relevant):
    if len(ranked) != len(relevant) or not ranked:
        raise ValueError("Aligned nonempty cases required")
    return sum(bool(set(a) & set(b)) for a, b in zip(ranked, relevant)) / len(ranked)


def mrr(ranked, relevant):
    if len(ranked) != len(relevant) or not ranked:
        raise ValueError("Aligned nonempty cases required")
    return sum(next((1 / i for i, item in enumerate(a, 1) if item in b), 0) for a, b in zip(ranked, relevant)) / len(ranked)
