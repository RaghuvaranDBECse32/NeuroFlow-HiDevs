"""Normalize citation identifiers and source metadata."""


def cite(source: dict) -> str:
    identifier = source.get("id") or source.get("chunk_id") or source.get("document_id")
    if not identifier:
        raise ValueError("source requires an id, chunk_id, or document_id")
    return f"[{identifier}]"


def source_payload(source: dict) -> dict:
    return {key: source[key] for key in ("id", "chunk_id", "document_id", "title", "uri", "page", "score") if key in source}
