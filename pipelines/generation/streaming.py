"""Server-sent-event framing for token streaming (Task 6)."""
import json
from collections.abc import AsyncIterator


def sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


async def stream_events(tokens: AsyncIterator[str], sources: list[dict], query_id: str):
    yield sse("sources", {"query_id": query_id, "sources": sources})
    parts = []
    try:
        async for token in tokens:
            parts.append(token)
            yield sse("token", {"query_id": query_id, "text": token})
    except Exception as exc:
        yield sse("error", {"query_id": query_id, "error": type(exc).__name__})
        return
    yield sse("done", {"query_id": query_id, "answer": "".join(parts)})
