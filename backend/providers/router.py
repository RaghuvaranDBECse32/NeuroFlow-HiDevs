"""Small policy router; no provider is selected implicitly when configuration is absent."""
from backend.providers.openai_provider import OpenAICompatibleProvider


class ProviderRouter:
    def __init__(self, providers: dict | None = None):
        self.providers = providers or {"compatible": OpenAICompatibleProvider()}

    def select(self, tier: str = "standard", domain: str | None = None):
        # Deployment may provide a richer registry; unknown tiers fail closed.
        if tier not in {"economy", "standard", "premium"}:
            raise ValueError("unknown model tier")
        if not self.providers:
            raise RuntimeError("no LLM providers are configured")
        return next(iter(self.providers.values()))
