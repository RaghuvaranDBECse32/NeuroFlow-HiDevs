"""Default handlers for the named pipelines in configs/pipelines.yaml (Task 8).

Handlers take (config, payload) and use the existing retrieval/answer baseline, so the
registry and executor can run end to end offline.
"""
from backend.core import answer, retrieve


async def retrieval_handler(config: dict, payload: dict) -> dict:
    records = payload.get("records") or []
    query = payload.get("query", "")
    if not query.strip():
        raise ValueError("query is required")
    retrieval = config.get("retrieval", {})
    generation = config.get("generation", {})
    hits = retrieve(query, records, int(retrieval.get("top_k", 8)))
    text, sources = answer(query, hits, int(generation.get("context_words", 6000)))
    return {"answer": text, "sources": sources, "strategies": retrieval.get("strategies", []),
            "model_tier": generation.get("model_tier", "standard")}


async def ingestion_handler(config: dict, payload: dict) -> dict:
    ext = str(payload.get("filename", "")).rsplit(".", 1)[-1].lower()
    allowed = config.get("ingestion", {}).get("formats", [])
    if ext not in allowed:
        raise ValueError(f"format '{ext}' not allowed; allowed: {allowed}")
    return {"accepted": True, "format": ext, "async": bool(config["ingestion"].get("async"))}


def default_handlers(registry: dict) -> dict:
    return {name: (ingestion_handler if "ingestion" in cfg else retrieval_handler)
            for name, cfg in registry.items()}
