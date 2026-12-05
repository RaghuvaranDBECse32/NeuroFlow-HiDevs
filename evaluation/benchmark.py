"""Measured retrieval benchmark on a small labelled set (Task 18). Prints real computed numbers."""
import json
import sys
from pathlib import Path

from backend.core import retrieve
from backend.retrieval.hybrid import hybrid_retrieve
from evaluation.metrics import hit_rate, mrr
from evaluation.metrics.ranking import ndcg_at_k, precision_at_k, recall_at_k

DATA = Path(__file__).parent / "data" / "benchmark.json"


def run(path: Path = DATA, k: int = 3) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    corpus, cases = data["corpus"], data["cases"]
    results = {}
    for name, fn in {"lexical": lambda q: retrieve(q, corpus, k),
                     "hybrid_lexical_rerank": lambda q: hybrid_retrieve(q, corpus, None, k)}.items():
        ranked = [[r["chunk_id"] for r in fn(c["query"])] for c in cases]
        rel = [c["relevant"] for c in cases]
        results[name] = {
            "hit_rate": hit_rate(ranked, rel), "mrr": mrr(ranked, rel),
            f"precision@{k}": sum(precision_at_k(a, b, k) for a, b in zip(ranked, rel)) / len(cases),
            f"recall@{k}": sum(recall_at_k(a, b, k) for a, b in zip(ranked, rel)) / len(cases),
            f"ndcg@{k}": sum(ndcg_at_k(a, b, k) for a, b in zip(ranked, rel)) / len(cases)}
    return {"n_cases": len(cases), "k": k, "results": results,
            "note": "Tiny synthetic set; no embeddings or LLM judge. Not evidence of production quality."}


if __name__ == "__main__":
    out = run()
    print(json.dumps(out, indent=2))
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps(out, indent=2), encoding="utf-8")
