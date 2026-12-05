"""Minimal standard-library client for the NeuroFlow API (Task 19)."""
import json
import urllib.request


class NeuroFlowClient:
    def __init__(self, base_url: str, token: str, timeout: float = 30.0):
        if not token:
            raise ValueError("token is required")
        self.base, self.token, self.timeout = base_url.rstrip("/"), token, timeout

    def _request(self, method: str, path: str, body: dict | None = None) -> dict:
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method, headers={
            "Authorization": f"Bearer {self.token}", "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:  # noqa: S310
            return json.loads(resp.read())

    def health(self) -> dict:
        return self._request("GET", "/health")

    def query(self, text: str, top_k: int = 8) -> dict:
        started = self._request("POST", "/query", {"query": text, "top_k": top_k})
        return self._request("GET", f"/query/{started['query_id']}")
