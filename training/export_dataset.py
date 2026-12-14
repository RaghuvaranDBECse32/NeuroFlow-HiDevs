"""Build a fine-tuning dataset from evaluations (Task 9). Only consented, highly rated, PII-scrubbed rows."""
import json
import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"\+?\d[\d\s().-]{8,}\d")


def scrub(text: str) -> str:
    return PHONE.sub("[PHONE]", EMAIL.sub("[EMAIL]", text))


def eligible(row: dict, min_rating: int = 4, min_score: float = 0.8) -> bool:
    """Require consent, rating >= threshold, and faithfulness strictly above threshold."""
    score, rating = row.get("faithfulness"), row.get("user_rating")
    return (bool(row.get("consent_for_training")) and isinstance(rating, int)
            and rating >= min_rating and isinstance(score, (int, float)) and score > min_score
            and isinstance(row.get("query"), str) and bool(row["query"].strip())
            and isinstance(row.get("answer"), str) and bool(row["answer"].strip()))


def export(rows: list[dict], path: str) -> int:
    n = 0
    with open(path, "w", encoding="utf-8") as f:
        for row in filter(eligible, rows):
            record = {"messages": [{"role": "user", "content": scrub(row["query"])},
                                   {"role": "assistant", "content": scrub(row["answer"])}]}
            f.write(json.dumps(record) + "\n")
            n += 1
    return n
