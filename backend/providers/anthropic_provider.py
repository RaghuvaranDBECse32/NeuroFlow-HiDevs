"""Minimal async Anthropic Messages API adapter; secrets come from environment."""
import os
import httpx
from backend.providers.base import Completion


class AnthropicProvider:
    def __init__(self, api_key: str | None = None, timeout: float = 30):
        self.api_key = api_key or os.environ["ANTHROPIC_API_KEY"]
        self.timeout = timeout

    async def complete(self, messages: list[dict], model: str | None = None) -> Completion:
        system = "\n".join(m["content"] for m in messages if m.get("role") == "system")
        turns = [{"role": m["role"], "content": m["content"]} for m in messages if m.get("role") != "system"]
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post("https://api.anthropic.com/v1/messages", headers={
                "x-api-key": self.api_key, "anthropic-version": "2023-06-01"}, json={
                "model": model or os.getenv("ANTHROPIC_MODEL", "claude-3-5-haiku-latest"),
                "max_tokens": 2048, "system": system, "messages": turns})
            response.raise_for_status()
            data = response.json()
        text = "".join(block.get("text", "") for block in data.get("content", []))
        usage = data.get("usage", {})
        return Completion(text, data.get("model", model or "anthropic"), usage.get("input_tokens"), usage.get("output_tokens"))

    async def stream(self, messages: list[dict], model: str | None = None):
        import json
        system = "\n".join(m["content"] for m in messages if m.get("role") == "system")
        turns = [{"role": m["role"], "content": m["content"]} for m in messages if m.get("role") != "system"]
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            async with client.stream("POST", "https://api.anthropic.com/v1/messages", headers={
                    "x-api-key": self.api_key, "anthropic-version": "2023-06-01"}, json={
                    "model": model or os.getenv("ANTHROPIC_MODEL", "claude-3-5-haiku-latest"),
                    "max_tokens": 2048, "system": system, "messages": turns, "stream": True}) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    try:
                        event = json.loads(line[5:].strip())
                    except json.JSONDecodeError:
                        continue
                    if event.get("type") == "content_block_delta":
                        text = event.get("delta", {}).get("text")
                        if text:
                            yield text
