"""Provider failover: bounded retries plus a circuit breaker per provider (Tasks 3 and 10)."""
from backend.resilience.circuit_breaker import CircuitBreaker, CircuitOpen
from backend.resilience.retry import retry


class AllProvidersFailed(RuntimeError):
    pass


class FallbackProvider:
    """Try providers in order; skip ones whose circuit is open; return the first success."""

    def __init__(self, providers: dict, attempts: int = 2, base_delay: float = 0.05,
                 timeout: float = 30.0, threshold: int = 3, reset_after: float = 30.0):
        if not providers:
            raise ValueError("at least one provider is required")
        self.providers = providers
        self.breakers = {n: CircuitBreaker(threshold, reset_after) for n in providers}
        self.attempts, self.base_delay, self.timeout = attempts, base_delay, timeout

    async def complete(self, messages: list[dict], model: str | None = None):
        errors: dict[str, str] = {}
        for name, provider in self.providers.items():
            breaker = self.breakers[name]
            try:
                breaker.allow()
            except CircuitOpen as exc:
                errors[name] = str(exc)
                continue
            try:
                result = await retry(lambda p=provider: p.complete(messages, model),
                                     self.attempts, self.base_delay, self.timeout)
            except Exception as exc:  # provider failure: record and fail over
                breaker.failure()
                errors[name] = f"{type(exc).__name__}: {exc}"
                continue
            breaker.success()
            return result
        raise AllProvidersFailed(errors)
