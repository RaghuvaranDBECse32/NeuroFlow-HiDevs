"""Deterministic token-overlap proxy; use a judge for semantic entailment."""
import re


def faithfulness(answer: str, context: str) -> float:
    claims = [s.strip() for s in re.split(r"[.!?]+", answer) if s.strip()]
    if not claims:
        return 0.0
    source = set(re.findall(r"\w+", context.lower()))
    return sum(bool(set(re.findall(r"\w+", claim.lower())) - {"the", "a", "an", "is", "are", "of", "to", "and"} <= source) for claim in claims) / len(claims)
