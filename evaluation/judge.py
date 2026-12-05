"""Optional RAGAS adapter; fails explicitly when optional dependency is absent."""


def evaluate_with_ragas(dataset):
    try:
        from ragas import evaluate
        from ragas.metrics import answer_relevancy, context_precision, context_recall, faithfulness
    except ImportError as exc:
        raise RuntimeError("Install the evaluation extra with RAGAS to run judge evaluation") from exc
    return evaluate(dataset, metrics=[faithfulness, answer_relevancy, context_precision, context_recall])
