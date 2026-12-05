"""Evaluate a JSONL dataset. Writes measurements only when explicitly run."""
import argparse
import json
from pathlib import Path
from evaluation.metrics import faithfulness, answer_relevance


def evaluate_file(source: Path, destination: Path) -> dict:
    rows = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        raise ValueError("evaluation dataset is empty")
    result = {"cases": len(rows), "measurements": "lexical proxies; not RAGAS or human-validated",
              "faithfulness_proxy_mean": sum(faithfulness(x["answer"], x["context"]) for x in rows) / len(rows),
              "answer_relevance_proxy_mean": sum(answer_relevance(x["question"], x["answer"]) for x in rows) / len(rows)}
    destination.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate_file(args.dataset, args.output), indent=2))
