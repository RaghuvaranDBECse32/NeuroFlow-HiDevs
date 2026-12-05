"""Recall of labeled relevant chunk IDs in retrieved context."""


def context_recall(retrieved: list[str], relevant: set[str]) -> float:
    return len(set(retrieved) & relevant) / len(relevant) if relevant else 0.0
