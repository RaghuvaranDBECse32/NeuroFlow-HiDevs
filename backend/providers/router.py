"""Configurable provider selection by tier and optional domain mapping."""
import os
from backend.providers.anthropic_provider import AnthropicProvider
from backend.providers.fallback import FallbackProvider
from backend.providers.ollama_provider import OllamaProvider
from backend.providers.openai_provider import OpenAICompatibleProvider


class ProviderRouter:
    def __init__(self, providers: dict | None = None):
        if providers is not None:
            self.providers = providers
        else:
            configured = os.getenv("LLM_PROVIDER", "compatible").lower()
            if configured == "anthropic":
                self.providers = {"anthropic": AnthropicProvider()}
            elif configured == "ollama":
                self.providers = {"ollama": OllamaProvider()}
            else:
                self.providers = {"compatible": OpenAICompatibleProvider()}
        self.fallback = FallbackProvider(self.providers) if len(self.providers) > 1 else None

    def select(self, tier: str = "standard", domain: str | None = None):
        # Deployment may provide a richer registry; unknown tiers fail closed.
        if tier not in {"economy", "standard", "premium"}:
            raise ValueError("unknown model tier")
        if not self.providers:
            raise RuntimeError("no LLM providers are configured")
        provider_name = os.getenv(f"LLM_{tier.upper()}_PROVIDER", "")
        if domain:
            domain_name = "LLM_DOMAIN_" + "".join(c if c.isalnum() else "_" for c in domain.upper())
            provider_name = os.getenv(domain_name, provider_name)
        if provider_name:
            if provider_name not in self.providers:
                raise ValueError(f"provider is not configured for tier/domain: {provider_name}")
            return self.providers[provider_name]
        return next(iter(self.providers.values()))
