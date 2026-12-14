"""Local Ollama chat adapter."""
import os
import httpx
from backend.providers.base import Completion


class OllamaProvider:
    def __init__(self, base_url: str | None = None, timeout: float = 60):
        self.base_url = (base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")).rstrip("/")
        self.timeout = timeout

    async def complete(self, messages: list[dict], model: str | None = None) -> Completion:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(self.base_url + "/api/chat", json={
                "model": model or os.getenv("OLLAMA_MODEL", "llama3.1"), "messages": messages, "stream": False})
            response.raise_for_status()
            data = response.json()
        usage_in, usage_out = data.get("prompt_eval_count"), data.get("eval_count")
        return Completion(data.get("message", {}).get("content", ""), data.get("model", model or "ollama"), usage_in, usage_out)

    async def stream(self, messages: list[dict], model: str | None = None):
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            async with client.stream("POST", self.base_url + "/api/chat", json={
                    "model": model or os.getenv("OLLAMA_MODEL", "llama3.1"), "messages": messages, "stream": True}) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line:
                        continue
                    try:
                        delta = httpx.Response(200, text=line).json().get("message", {}).get("content")
                    except ValueError:
                        continue
                    if delta:
                        yield delta
