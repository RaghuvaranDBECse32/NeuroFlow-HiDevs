"""Minimal standard-library client for the NeuroFlow API (Task 19)."""
import json
import mimetypes
import uuid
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

    def upload(self, path: str) -> dict:
        """Upload a local file as multipart form data to the prototype API."""
        boundary = "----NeuroFlow" + uuid.uuid4().hex
        filename = path.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
        with open(path, "rb") as source:
            payload = source.read()
        content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
                f"filename=\"{filename}\"\r\nContent-Type: {content_type}\r\n\r\n").encode()
        body += payload + f"\r\n--{boundary}--\r\n".encode()
        req = urllib.request.Request(self.base + "/ingest", data=body, method="POST", headers={
            "Authorization": f"Bearer {self.token}", "Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(req, timeout=self.timeout) as response:
            return json.loads(response.read())

    def stream(self, query_id: str):
        """Yield parsed SSE events as `(event_name, JSON data)` tuples."""
        req = urllib.request.Request(self.base + f"/query/{query_id}/stream", headers={
            "Authorization": f"Bearer {self.token}", "Accept": "text/event-stream"})
        with urllib.request.urlopen(req, timeout=self.timeout) as response:
            event = "message"
            data = []
            for raw in response:
                line = raw.decode("utf-8").rstrip("\r\n")
                if not line:
                    if data:
                        yield event, json.loads("\n".join(data))
                    event, data = "message", []
                elif line.startswith("event:"):
                    event = line[6:].strip()
                elif line.startswith("data:"):
                    data.append(line[5:].strip())
            if data:
                yield event, json.loads("\n".join(data))
