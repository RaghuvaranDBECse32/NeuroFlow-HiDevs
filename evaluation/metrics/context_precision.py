"""Precision of retrieved chunk IDs against labeled relevant IDs."""


def context_precision(retrieved: list[str], relevant: set[str]) -> float:
    return sum(item in relevant for item in retrieved) / len(retrieved) if retrieved else 0.0
