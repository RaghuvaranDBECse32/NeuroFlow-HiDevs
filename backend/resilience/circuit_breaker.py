"""In-process circuit breaker; use shared storage for multi-worker deployments."""
import time


class CircuitOpen(RuntimeError):
    pass


class CircuitBreaker:
    def __init__(self, threshold: int = 5, reset_after: float = 30):
        if threshold < 1 or reset_after <= 0:
            raise ValueError("invalid circuit policy")
        self.threshold, self.reset_after = threshold, reset_after
        self.failures, self.opened_at = 0, None

    def allow(self) -> None:
        if self.opened_at is None:
            return
        if time.monotonic() - self.opened_at < self.reset_after:
            raise CircuitOpen("provider circuit is open")
        self.opened_at = None

    def success(self) -> None:
        self.failures, self.opened_at = 0, None

    def failure(self) -> None:
        self.failures += 1
        if self.failures >= self.threshold:
            self.opened_at = time.monotonic()
