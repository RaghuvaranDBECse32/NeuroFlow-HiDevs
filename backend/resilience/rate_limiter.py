"""Token bucket limiter suitable for one process; use Redis in a distributed deployment."""
import time


class TokenBucket:
    def __init__(self, rate: float, capacity: int):
        if rate <= 0 or capacity < 1:
            raise ValueError("rate and capacity must be positive")
        self.rate, self.capacity = rate, float(capacity)
        self.tokens, self.updated = float(capacity), time.monotonic()

    def consume(self, amount: float = 1) -> bool:
        now = time.monotonic()
        self.tokens = min(self.capacity, self.tokens + (now - self.updated) * self.rate)
        self.updated = now
        if amount <= 0 or amount > self.tokens:
            return False
        self.tokens -= amount
        return True
