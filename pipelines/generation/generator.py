"""Provider-neutral async generation and progressive SSE framing."""
import json
from collections.abc import AsyncIterator, Awaitable, Callable


async def generate(prompt: dict, completion: Callable[[dict], Awaitable[str]]) -> str:
    answer = await completion(prompt)
    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("provider returned an empty answer")
    return answer


async def sse_events(query_id: str, answer: str, sources: list[dict]) -> AsyncIterator[str]:
    yield "event: sources\ndata: " + json.dumps({"query_id": query_id, "sources": sources}) + "\n\n"
    for start in range(0, len(answer), 32):
        yield "event: token\ndata: " + json.dumps({"query_id": query_id, "text": answer[start:start + 32]}) + "\n\n"
    yield "event: done\ndata: " + json.dumps({"query_id": query_id}) + "\n\n"
