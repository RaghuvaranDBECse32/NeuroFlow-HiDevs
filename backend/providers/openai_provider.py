"""OpenAI-compatible async chat provider (works with compatible endpoints)."""
import os
import json
import httpx
from backend.providers.base import Completion


class OpenAICompatibleProvider:
    def __init__(self, base_url: str | None = None, api_key: str | None = None,
                 timeout: float = 30, transport: httpx.AsyncBaseTransport | None = None):
        self.base_url = (base_url or os.environ["LLM_BASE_URL"]).rstrip("/")
        self.api_key = api_key if api_key is not None else os.getenv("LLM_API_KEY", "")
        self.timeout = timeout
        self.transport = transport

    async def complete(self, messages: list[dict], model: str | None = None) -> Completion:
        async with httpx.AsyncClient(timeout=self.timeout, transport=self.transport) as client:
            response = await client.post(self.base_url + "/chat/completions",
                headers={"Authorization": "Bearer " + self.api_key},
                json={"model": model or os.environ["LLM_MODEL"], "messages": messages})
            response.raise_for_status()
            data = response.json()
        usage = data.get("usage", {})
        return Completion(data["choices"][0]["message"]["content"], data.get("model", model or os.environ["LLM_MODEL"]), usage.get("prompt_tokens"), usage.get("completion_tokens"))

    async def stream(self, messages: list[dict], model: str | None = None):
        """Yield upstream OpenAI-compatible SSE deltas as they arrive."""
        async with httpx.AsyncClient(timeout=self.timeout, transport=self.transport) as client:
            async with client.stream("POST", self.base_url + "/chat/completions",
                    headers={"Authorization": "Bearer " + self.api_key},
                    json={"model": model or os.environ["LLM_MODEL"],
                          "messages": messages, "stream": True}) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    payload = line[5:].strip()
                    if payload == "[DONE]":
                        break
                    try:
                        event = json.loads(payload)
                    except json.JSONDecodeError:
                        continue
                    delta = event.get("choices", [{}])[0].get("delta", {}).get("content")
                    if isinstance(delta, str) and delta:
                        yield delta
