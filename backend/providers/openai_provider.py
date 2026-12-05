"""OpenAI-compatible async chat provider (works with compatible endpoints)."""
import os
import httpx
from backend.providers.base import Completion


class OpenAICompatibleProvider:
    def __init__(self, base_url: str | None = None, api_key: str | None = None, timeout: float = 30):
        self.base_url = (base_url or os.environ["LLM_BASE_URL"]).rstrip("/")
        self.api_key = api_key if api_key is not None else os.getenv("LLM_API_KEY", "")
        self.timeout = timeout

    async def complete(self, messages: list[dict], model: str | None = None) -> Completion:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(self.base_url + "/chat/completions",
                headers={"Authorization": "Bearer " + self.api_key},
                json={"model": model or os.environ["LLM_MODEL"], "messages": messages})
            response.raise_for_status()
            data = response.json()
        usage = data.get("usage", {})
        return Completion(data["choices"][0]["message"]["content"], data.get("model", model or os.environ["LLM_MODEL"]), usage.get("prompt_tokens"), usage.get("completion_tokens"))

    async def stream(self, messages: list[dict], model: str | None = None):
        # Streaming requires provider-specific SSE parsing. Use complete() until implemented.
        result = await self.complete(messages, model)
        for start in range(0, len(result.text), 32):
            yield result.text[start:start + 32]
