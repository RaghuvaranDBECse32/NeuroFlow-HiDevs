"""Structured JSON logging, request IDs and Prometheus-style metrics (Task 12). Framework-free."""
import json
import logging
import threading
import time
import uuid
from collections import defaultdict


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {"ts": round(record.created, 3), "level": record.levelname,
                   "logger": record.name, "msg": record.getMessage()}
        payload.update(getattr(record, "fields", {}))
        return json.dumps(payload, default=str)


def get_logger(name: str = "neuroflow") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


class Metrics:
    def __init__(self):
        self._lock = threading.Lock()
        self.counters: dict[tuple, int] = defaultdict(int)
        self.latency_sum: dict[str, float] = defaultdict(float)
        self.latency_count: dict[str, int] = defaultdict(int)

    def observe(self, path: str, status: int, seconds: float) -> None:
        with self._lock:
            self.counters[(path, status)] += 1
            self.latency_sum[path] += seconds
            self.latency_count[path] += 1

    def render(self) -> str:
        lines = ["# TYPE neuroflow_requests_total counter"]
        with self._lock:
            for (path, status), n in sorted(self.counters.items()):
                lines.append(f'neuroflow_requests_total{{path="{path}",status="{status}"}} {n}')
            lines.append("# TYPE neuroflow_request_seconds summary")
            for path in sorted(self.latency_sum):
                lines.append(f'neuroflow_request_seconds_sum{{path="{path}"}} {self.latency_sum[path]:.6f}')
                lines.append(f'neuroflow_request_seconds_count{{path="{path}"}} {self.latency_count[path]}')
        return "\n".join(lines) + "\n"


METRICS = Metrics()


class ObservabilityMiddleware:
    """Pure ASGI middleware: adds X-Request-ID, logs one JSON line per request, records metrics."""

    def __init__(self, app, metrics: Metrics = METRICS):
        self.app, self.metrics, self.log = app, metrics, get_logger()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        rid = uuid.uuid4().hex
        start, status = time.perf_counter(), 500

        async def send_wrapper(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                message.setdefault("headers", []).append((b"x-request-id", rid.encode()))
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            elapsed = time.perf_counter() - start
            self.metrics.observe(scope["path"], status, elapsed)
            self.log.info("request", extra={"fields": {"request_id": rid, "path": scope["path"],
                          "method": scope["method"], "status": status, "ms": round(elapsed * 1000, 2)}})
