"""Lexical query-answer relevance proxy, not a semantic judge."""
import re


def answer_relevance(question: str, answer: str) -> float:
    q = set(re.findall(r"\w+", question.lower()))
    a = set(re.findall(r"\w+", answer.lower()))
    return len(q & a) / len(q) if q else 0.0
